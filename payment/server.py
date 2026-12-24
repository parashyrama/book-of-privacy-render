"""Privacy Payment System. Local, same-origin checkout. No wallet spending methods.

Local mode (start-book.bat) is unchanged: 127.0.0.1:8787, _private/settings.json,
_private/wallet.json, BasicSwapFresh, SQLite storage, browser opens.

Hosted mode (Render) activates when RENDER=true or PORT is set, or when any hosted
setting (PUBLIC_ORIGIN, TURSO_DATABASE_URL, APPS_SCRIPT_URL, CLIENT_MANIFEST, STATE_DIR,
WALLET_RPC_URL)
is present. Hosted settings come from environment variables only. See render.yaml
storage: Turso, or Google Sheets via Apps Script as a fallback."""
import base64
import binascii
import gzip
import hashlib
import getpass
import io
import hmac
import json
import os
import sys
import re
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path
from urllib.parse import urlsplit

import requests
from flask import Flask, abort, jsonify, request, send_from_directory, session
from requests.auth import HTTPDigestAuth

ROOT = Path(__file__).resolve().parent
PRIVATE = ROOT / "_private"
PRICE = 10_000_000_000
CONFIRMATIONS = 10
HOSTED_SETTINGS = ("PUBLIC_ORIGIN", "TURSO_DATABASE_URL", "APPS_SCRIPT_URL", "CLIENT_MANIFEST", "STATE_DIR", "WALLET_RPC_URL")
INVOICE_COLUMNS = ("id", "owner", "address", "account", "minor", "amount", "created", "paid", "key_hash")


def local_options():
    path = PRIVATE / "settings.json"
    return json.loads(path.read_text("utf-8-sig")) if path.is_file() else {}


def env_text(name):
    return os.environ.get(name, "").strip()


def env_flag(name):
    return env_text(name).lower() in {"1", "true", "yes", "on"}


def hosted_mode():
    return env_flag("RENDER") or bool(env_text("PORT")) or any(env_text(name) for name in HOSTED_SETTINGS)


def cloudflare_access_headers():
    """Cloudflare Access service-token headers for a tunneled wallet RPC, if both are set."""
    client_id = env_text("CF_ACCESS_CLIENT_ID")
    client_secret = env_text("CF_ACCESS_CLIENT_SECRET")
    if client_id and client_secret:
        return {"CF-Access-Client-Id": client_id, "CF-Access-Client-Secret": client_secret}
    return {}


class Offline(Exception):
    pass


class Wallet:
    def __init__(self, config):
        self.config = config
        self.address = config.get("address")

    def endpoint(self):
        url = self.config.get("url")
        if url:
            parts = urlsplit(url)
            if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username:
                raise Offline("Invalid wallet RPC URL.")
            return url
        port = self.config.get("port")
        if not (isinstance(port, int) and 0 < port < 65536):
            raise Offline
        return f"http://127.0.0.1:{port}/json_rpc"

    def call(self, method, **params):
        url = self.endpoint()
        if not (self.config.get("username") and self.config.get("password")):
            raise Offline
        try:
            with requests.Session() as client:
                client.trust_env = False
                response = client.post(
                    url,
                    json={"jsonrpc": "2.0", "id": "book", "method": method, "params": params},
                    auth=HTTPDigestAuth(self.config["username"], self.config["password"]),
                    headers=cloudflare_access_headers() or None,
                    allow_redirects=False, timeout=(3, 15))
                if response.status_code == 401:
                    raise Offline("RPC login rejected. Check the active BasicSwap data folder.")
                response.raise_for_status()
                payload = response.json()
                if payload.get("error"):
                    raise Offline(f"Wallet rejected {method} (RPC error {payload['error'].get('code')}).")
                result = payload["result"]
                if not isinstance(result, dict):
                    raise Offline
                return result
        except requests.Timeout:
            raise Offline("Wallet timed out. Wait for synchronization and retry.") from None
        except requests.RequestException:
            raise Offline("Wallet connection failed. Check BasicSwap and the RPC port.") from None
        except (ValueError, KeyError, TypeError, AttributeError):
            raise Offline("Invalid wallet RPC response.") from None

    def account(self):
        if not self.address:
            raise Offline("Set your receiving address in _private/settings.json first.")
        index = self.call("get_address_index", address=self.address).get("index", {})
        if not isinstance(index.get("major"), int):
            raise Offline
        return index["major"]

    def allocate(self):
        account = self.account()
        result = self.call("create_address", account_index=account, label="Privacy Payment System")
        address = result.get("address", "")
        minor = result.get("address_index")
        if (not re.fullmatch(r"8[1-9A-HJ-NP-Za-km-z]{94}", address)
                or address == self.address or not isinstance(minor, int) or minor <= 0):
            raise Offline
        if self.call("get_address_index", address=address).get("index") != {"major": account, "minor": minor}:
            raise Offline
        self.call("store")
        return address, account, minor

    def transfers(self, row):
        if self.account() != row["account"]:
            raise Offline
        return self.call("get_transfers", account_index=row["account"],
                         subaddr_indices=[row["minor"]], pool=True, **{"in": True})


def local_view_wallet():
    """True when render_start.py runs a view-only wallet on this instance (ephemeral disk)."""
    return env_flag("WALLET_RPC_LOCAL_VIEW")


def subaddress_taken(store, account, minor, address):
    """True if an invoice already uses this subaddress (Turso/SQLite). Unknown stores: False."""
    sql = "SELECT id FROM invoices WHERE (account = ? AND minor = ?) OR address = ? LIMIT 1"
    if hasattr(store, "query"):
        return bool(store.query(sql, account, minor, address))
    if hasattr(store, "connect") and hasattr(store, "database"):
        with closing(store.connect()) as db:
            return db.execute(sql, (account, minor, address)).fetchone() is not None
    return False


def allocate_fresh(wallet, store):
    """Allocate a subaddress that no stored invoice uses.

    The local view-only wallet is rebuilt from keys after every Render restart, so its
    next create_address can repeat indices already stored in Turso. Skip those."""
    for _ in range(10000):
        address, account, minor = wallet.allocate()
        if not local_view_wallet() or not subaddress_taken(store, account, minor, address):
            return address, account, minor
    raise Offline("Could not allocate an unused subaddress.")


def progress(row, transfers):
    # Count a transaction once, even while it moves from pool to blockchain.
    seen = set()
    total = confirmed = 0
    count = 0
    for group in ("in", "pool"):
        for tx in transfers.get(group, []):
            txid = tx.get("txid", "")
            index = {"major": row["account"], "minor": row["minor"]}
            if (not re.fullmatch("[0-9a-f]{64}", txid) or txid in seen
                    or tx.get("double_spend_seen") or tx.get("subaddr_index") != index
                    or tx.get("address") != row["address"]
                    or any(i != index for i in tx.get("subaddr_indices", []))):
                continue
            amount = tx.get("amount")
            if type(amount) is not int or amount <= 0:
                continue
            seen.add(txid)
            total += amount
            if group == "in":
                depth = tx.get("confirmations", 0)
                if depth >= CONFIRMATIONS and not tx.get("locked") and not tx.get("unlock_time"):
                    confirmed += amount
                count = max(count, min(depth, CONFIRMATIONS))
    state = "waiting"
    if confirmed >= row["amount"]:
        state = "confirmed"
    elif total >= row["amount"]:
        state = "confirming" if count else "detected"
    elif total:
        state = "insufficient"
    return dict(stage=state, received=total, confirmed=confirmed, count=count, required=CONFIRMATIONS)


# ---------------------------------------------------------------- storage


class SqliteStore:
    """Default local storage: book.sqlite3 in the state folder."""

    def __init__(self, database):
        self.database = Path(database)
        with closing(self.connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value BLOB);
                CREATE TABLE IF NOT EXISTS invoices (
                  id TEXT PRIMARY KEY, owner TEXT UNIQUE, address TEXT UNIQUE,
                  account INTEGER, minor INTEGER, amount INTEGER, created INTEGER,
                  paid INTEGER, key_hash TEXT UNIQUE, UNIQUE(account, minor)
                );
            """)
            db.execute("INSERT OR IGNORE INTO settings VALUES ('secret', ?)", (secrets.token_bytes(32),))
            self._secret = db.execute("SELECT value FROM settings WHERE name='secret'").fetchone()[0]

    def connect(self):
        db = sqlite3.connect(self.database, timeout=35)
        db.row_factory = sqlite3.Row
        return db

    def secret(self):
        return self._secret

    @contextmanager
    def invoice_lock(self):
        # Serialize "find or create invoice" so one browser never gets two subaddresses.
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db

    def by_owner(self, tx, owner):
        return tx.execute("SELECT * FROM invoices WHERE owner=?", (owner,)).fetchone()

    def insert(self, tx, row):
        tx.execute("INSERT INTO invoices VALUES (?,?,?,?,?,?,?,NULL,NULL)",
                   tuple(row[name] for name in INVOICE_COLUMNS[:7]))

    def owned(self, invoice_id, owner):
        with closing(self.connect()) as db:
            return db.execute("SELECT * FROM invoices WHERE id=? AND owner=?", (invoice_id, owner)).fetchone()

    def mark_paid(self, invoice_id, paid, key_hash):
        with closing(self.connect()) as db, db:
            db.execute("UPDATE invoices SET paid=?, key_hash=? WHERE id=? AND paid IS NULL",
                       (paid, key_hash, invoice_id))

    def paid_by_key_hash(self, key_hash):
        with closing(self.connect()) as db:
            return db.execute("SELECT id FROM invoices WHERE paid IS NOT NULL AND key_hash=?",
                              (key_hash,)).fetchone()

    def is_paid(self, invoice_id):
        with closing(self.connect()) as db:
            return db.execute("SELECT 1 FROM invoices WHERE id=? AND paid IS NOT NULL",
                              (invoice_id,)).fetchone() is not None

    def paid_by_owner(self, owner):
        with closing(self.connect()) as db:
            return db.execute("SELECT id FROM invoices WHERE owner=? AND paid IS NOT NULL", (owner,)).fetchone()


class SheetStore:
    """Hosted storage: a Google Sheet behind an Apps Script web app (apps-script/Code.gs).

    Every call is an HTTPS POST of JSON {"token", "action", ...} to the web app URL.
    Apps Script answers with a redirect to script.googleusercontent.com that must be
    fetched with GET, which requests does when following the redirect."""

    def __init__(self, url, token, timeout=(5, 30)):
        parts = urlsplit(url)
        if parts.scheme != "https" or not parts.hostname:
            raise Offline("APPS_SCRIPT_URL must be an https:// Apps Script web app URL.")
        if not token or len(token) < 16:
            raise Offline("APPS_SCRIPT_TOKEN must be set (at least 16 characters).")
        self.url = url
        self.token = token
        self.timeout = timeout

    def call(self, action, **fields):
        body = dict(fields, token=self.token, action=action)
        try:
            with requests.Session() as client:
                response = client.post(self.url, json=body, timeout=self.timeout, allow_redirects=True)
                response.raise_for_status()
                payload = response.json()
        except requests.Timeout:
            raise Offline("Storage timed out.") from None
        except (requests.RequestException, ValueError):
            raise Offline("Storage unavailable.") from None
        if not isinstance(payload, dict) or payload.get("ok") is not True:
            raise Offline("Storage rejected the request.")
        return payload

    @staticmethod
    def row(value):
        if value is None:
            return None
        if not isinstance(value, dict):
            raise Offline("Invalid storage response.")
        row = {}
        for name in INVOICE_COLUMNS:
            item = value.get(name)
            if name in {"account", "minor", "amount", "created", "paid"} and item not in (None, ""):
                try:
                    item = int(item)
                except (TypeError, ValueError):
                    raise Offline("Invalid storage response.") from None
            if item == "":
                item = None
            row[name] = item
        if not isinstance(row["id"], str) or not isinstance(row["owner"], str):
            raise Offline("Invalid storage response.")
        return row

    def secret(self):
        value = self.call("secret").get("secret")
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise Offline("Invalid storage secret.")
        return bytes.fromhex(value)

    @contextmanager
    def invoice_lock(self):
        # The Apps Script serializes creation with LockService.
        yield None

    def by_owner(self, tx, owner):
        return self.row(self.call("by_owner", owner=owner).get("row"))

    def insert(self, tx, row):
        # Returns the stored row: an existing invoice for this owner wins.
        return self.row(self.call("create", row={name: row[name] for name in INVOICE_COLUMNS[:7]}).get("row"))

    def owned(self, invoice_id, owner):
        return self.row(self.call("owned", id=invoice_id, owner=owner).get("row"))

    def mark_paid(self, invoice_id, paid, key_hash):
        self.call("mark_paid", id=invoice_id, paid=paid, key_hash=key_hash)

    def paid_by_key_hash(self, key_hash):
        return self.row(self.call("paid_by_key_hash", key_hash=key_hash).get("row"))

    def is_paid(self, invoice_id):
        row = self.row(self.call("get", id=invoice_id).get("row"))
        return row is not None and row["paid"] is not None

    def paid_by_owner(self, owner):
        row = self.row(self.call("by_owner", owner=owner).get("row"))
        return row if row is not None and row["paid"] is not None else None


class TursoStore:
    """Hosted storage on Turso (libSQL) over the HTTPS Hrana pipeline API, using requests only.

    POST <https-url>/v2/pipeline with Authorization: Bearer <TURSO_AUTH_TOKEN>.
    A libsql:// URL is converted to https:// automatically."""

    SCHEMA = (
        "CREATE TABLE IF NOT EXISTS invoices (id TEXT PRIMARY KEY, owner TEXT NOT NULL, "
        "address TEXT NOT NULL, account INTEGER NOT NULL, minor INTEGER NOT NULL, "
        "amount INTEGER NOT NULL, created INTEGER NOT NULL, paid INTEGER NOT NULL DEFAULT 0, "
        "key_hash TEXT NOT NULL DEFAULT '')",
        "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
        # Match the local SQLite uniqueness rules.
        "CREATE UNIQUE INDEX IF NOT EXISTS invoices_owner ON invoices(owner)",
        "CREATE UNIQUE INDEX IF NOT EXISTS invoices_address ON invoices(address)",
        "CREATE UNIQUE INDEX IF NOT EXISTS invoices_account_minor ON invoices(account, minor)",
    )

    def __init__(self, url, token, timeout=(5, 20)):
        url = url.strip().rstrip("/")
        for prefix in ("libsql://", "wss://"):
            if url.lower().startswith(prefix):
                url = "https://" + url[len(prefix):]
        parts = urlsplit(url)
        loopback = parts.hostname in {"127.0.0.1", "localhost", "::1"}
        if not parts.hostname or parts.username or not (
                parts.scheme == "https" or (parts.scheme == "http" and loopback)):
            raise Offline("TURSO_DATABASE_URL must be a libsql:// or https:// Turso database URL.")
        if not token:
            raise Offline("TURSO_AUTH_TOKEN must be set.")
        self.url = url
        self.endpoint = url + "/v2/pipeline"
        self.token = token
        self.timeout = timeout
        self.batch([(sql, ()) for sql in self.SCHEMA])

    @staticmethod
    def arg(value):
        if value is None:
            return {"type": "null"}
        if isinstance(value, bool):
            value = int(value)
        if isinstance(value, int):
            return {"type": "integer", "value": str(value)}
        return {"type": "text", "value": str(value)}

    @staticmethod
    def cell(value):
        kind = value.get("type")
        if kind == "null":
            return None
        if kind == "integer":
            return int(value["value"])
        if kind == "float":
            return float(value["value"])
        if kind == "blob":
            return base64.b64decode(value.get("base64", ""))
        return value.get("value")

    def batch(self, statements):
        """Run statements in order on one stream. Returns a list of row lists (dicts by column)."""
        body = {"requests": [{"type": "execute", "stmt": {"sql": sql, "args": [self.arg(a) for a in args]}}
                             for sql, args in statements] + [{"type": "close"}]}
        try:
            with requests.Session() as client:
                response = client.post(self.endpoint, json=body, timeout=self.timeout,
                                       headers={"Authorization": f"Bearer {self.token}"},
                                       allow_redirects=False)
                if response.status_code in (401, 403):
                    raise Offline("Turso rejected TURSO_AUTH_TOKEN.")
                response.raise_for_status()
                payload = response.json()
        except requests.Timeout:
            raise Offline("Storage timed out.") from None
        except (requests.RequestException, ValueError):
            raise Offline("Storage unavailable.") from None
        results = payload.get("results") if isinstance(payload, dict) else None
        if not isinstance(results, list) or len(results) < len(statements):
            raise Offline("Invalid storage response.")
        output = []
        for item in results[:len(statements)]:
            if not isinstance(item, dict) or item.get("type") != "ok":
                raise Offline("Storage rejected a statement.")
            try:
                result = item["response"]["result"]
                names = [col["name"] for col in result["cols"]]
                output.append([dict(zip(names, (self.cell(c) for c in row))) for row in result["rows"]])
            except (KeyError, TypeError, ValueError):
                raise Offline("Invalid storage response.") from None
        return output

    def query(self, sql, *args):
        return self.batch([(sql, args)])[0]

    @staticmethod
    def row(rows):
        if not rows:
            return None
        row = {name: rows[0].get(name) for name in INVOICE_COLUMNS}
        if not row["paid"]:  # 0 means unpaid in the Turso schema.
            row["paid"] = None
        if row["key_hash"] == "":
            row["key_hash"] = None
        return row

    def secret(self):
        self.query("INSERT OR IGNORE INTO settings (key, value) VALUES ('secret', ?)", secrets.token_hex(32))
        rows = self.query("SELECT value FROM settings WHERE key = 'secret'")
        value = rows[0]["value"] if rows else None
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise Offline("Invalid storage secret.")
        return bytes.fromhex(value)

    @contextmanager
    def invoice_lock(self):
        # Unique indexes make "insert if absent" atomic; no cross-request lock is needed.
        yield None

    def by_owner(self, tx, owner):
        return self.row(self.query("SELECT * FROM invoices WHERE owner = ?", owner))

    def insert(self, tx, row):
        # Returns the stored row: an existing invoice for this owner wins.
        _, rows = self.batch([
            ("INSERT OR IGNORE INTO invoices (id, owner, address, account, minor, amount, created) "
             "VALUES (?, ?, ?, ?, ?, ?, ?)", tuple(row[name] for name in INVOICE_COLUMNS[:7])),
            ("SELECT * FROM invoices WHERE owner = ?", (row["owner"],)),
        ])
        return self.row(rows)

    def owned(self, invoice_id, owner):
        return self.row(self.query("SELECT * FROM invoices WHERE id = ? AND owner = ?", invoice_id, owner))

    def mark_paid(self, invoice_id, paid, key_hash):
        self.query("UPDATE invoices SET paid = ?, key_hash = ? WHERE id = ? AND paid = 0",
                   paid, key_hash, invoice_id)

    def paid_by_key_hash(self, key_hash):
        if not key_hash:
            return None
        return self.row(self.query("SELECT * FROM invoices WHERE paid <> 0 AND key_hash = ?", key_hash))

    def is_paid(self, invoice_id):
        if not isinstance(invoice_id, str):
            return False
        row = self.row(self.query("SELECT * FROM invoices WHERE id = ?", invoice_id))
        return row is not None and row["paid"] is not None

    def paid_by_owner(self, owner):
        if not owner:
            return None
        row = self.row(self.query("SELECT * FROM invoices WHERE owner = ?", owner))
        return row if row is not None and row["paid"] is not None else None


def remote_storage():
    return bool(env_text("TURSO_DATABASE_URL") or env_text("APPS_SCRIPT_URL"))


def make_store(state):
    """Turso if TURSO_DATABASE_URL is set, else Apps Script sheet if APPS_SCRIPT_URL is set, else SQLite."""
    turso = env_text("TURSO_DATABASE_URL")
    if turso:
        return TursoStore(turso, os.environ.get("TURSO_AUTH_TOKEN", "").strip())
    url = env_text("APPS_SCRIPT_URL")
    if url:
        return SheetStore(url, env_text("APPS_SCRIPT_TOKEN"))
    return SqliteStore(Path(state) / "book.sqlite3")


# ---------------------------------------------------------------- protected content


def decode_chapter(value):
    """Decode a base64 (optionally gzip-compressed) environment value as UTF-8 text."""
    try:
        raw = base64.b64decode("".join(value.split()), validate=True)
    except (binascii.Error, ValueError):
        raise Offline("Protected chapter environment value is not valid base64.") from None
    if raw[:2] == b"\x1f\x8b":
        try:
            raw = gzip.decompress(raw)
        except (OSError, EOFError):
            raise Offline("Protected chapter environment value is not valid gzip.") from None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Offline("Protected chapter environment value is not UTF-8.") from None


def protected_override(lang):
    """Return chapter text from PROTECTED_<LANG>_PATH or CHAPTER_8_<LANG>_B64, else None."""
    encoded = env_text(f"CHAPTER_8_{lang.upper()}_B64")
    if encoded:
        return decode_chapter(encoded)
    path = env_text(f"PROTECTED_{lang.upper()}_PATH")
    if path:
        try:
            return Path(path).read_text("utf8")
        except OSError:
            raise Offline(f"Protected {lang} chapter file is missing.") from None
    return None


def public_origins():
    origins = []
    for name in ("PUBLIC_ORIGIN", "RENDER_EXTERNAL_URL"):
        for value in env_text(name).split(","):
            value = value.strip().rstrip("/")
            if not value:
                continue
            parts = urlsplit(value)
            if parts.scheme not in {"http", "https"} or not parts.netloc or parts.path:
                raise Offline(f"{name} must look like https://your-service.onrender.com")
            origins.append((value.lower(), parts.netloc.lower()))
    return origins


def create_app(private=PRIVATE, wallet=None, enabled=False, client=None, store=None):
    app = Flask(__name__, static_folder=None)
    private = Path(private)
    origins = public_origins()
    if store is None:
        if not remote_storage():
            private.mkdir(exist_ok=True)
        store = make_store(private)
    site = json.loads(client.read_text("utf8")) if client else {}
    files = set(site.get("assets", []))
    overrides = {lang: protected_override(lang) for lang in site.get("protected", {})}
    protected = {lang: (None if overrides[lang] is not None else client.parent / name)
                 for lang, name in site.get("protected", {}).items()}

    def content_ready():
        if not client:
            return True  # Standalone checkout has no protected chapter.
        return bool(protected) and all(overrides[lang] is not None or path.is_file()
                                       for lang, path in protected.items())

    if client:
        public = {client.parent / name for name in files | {site["page"]}}
        for path in public:
            # Permit explicitly listed images one level below the client root.
            folder = path.parent
            if folder != client.parent and not (
                folder.parent == client.parent
                and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", folder.name)
                and folder.resolve() == folder.absolute()
                and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".avif"}
                and path != client.parent / site["page"]
            ):
                raise Offline("Invalid client asset folder or file type.")
            if path.is_symlink() or path in protected.values():
                raise Offline("Client assets must be public regular files.")
        if not content_ready() or not all(path.is_file() for path in public):
            raise Offline("Missing client assets or protected content.")

    book_secret = env_text("BOOK_SECRET")
    secret = hashlib.sha256(b"book-secret:" + book_secret.encode()).digest() if book_secret else store.secret()
    app.secret_key = hmac.digest(secret, b"cookies", "sha256")
    app.config.update(MAX_CONTENT_LENGTH=4096, SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Strict", SESSION_COOKIE_NAME="book_session",
                      PERMANENT_SESSION_LIFETIME=365 * 86400, SESSION_REFRESH_EACH_REQUEST=False)
    if origins:
        from werkzeug.middleware.proxy_fix import ProxyFix
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
        if any(origin.startswith("https://") for origin, _ in origins):
            app.config["SESSION_COOKIE_SECURE"] = True
    allowed_hosts = {host for _, host in origins}
    allowed_origins = {origin for origin, _ in origins}

    def key_for(invoice_id):
        return "BOOK-" + hmac.new(secret, invoice_id.encode(), hashlib.sha256).hexdigest()

    @app.before_request
    def protect():
        if origins:
            if request.host.lower() not in allowed_hosts:
                abort(403)
            if request.method == "POST" and ((request.headers.get("Origin") or "").lower().rstrip("/")
                                             not in allowed_origins or not request.is_json):
                abort(403)
        else:
            if request.host != "127.0.0.1:8787":
                abort(403)
            if request.method == "POST" and (request.headers.get("Origin") != "http://127.0.0.1:8787"
                                             or not request.is_json):
                abort(403)
        if request.method == "POST" and not isinstance(request.get_json(), dict):
            abort(400)

    @app.after_request
    def headers(response):
        response.headers.update({"Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
                                 "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff"})
        return response

    @app.errorhandler(Offline)
    def unavailable(error):
        return jsonify(error="Wallet unavailable. Keep your invoice and check again later."), 503

    @app.get("/healthz")
    def healthz():
        return jsonify(ok=True)

    from monitor_blueprint import create_monitor_blueprint
    app.register_blueprint(create_monitor_blueprint(store=store, wallet=wallet))

    @app.get("/")
    @app.get("/pay")
    def reader():
        if "owner" not in session:
            session.permanent = True
            session["owner"] = secrets.token_urlsafe(32)
        if client and request.path == "/":
            page = (client.parent / site["page"]).read_text("utf8")
            page = re.sub(r"<!--static-only-->.*?<!--/static-only-->", "", page, flags=re.S)
            return re.sub(r"<!--local:(.*?)-->", r"\1", page, flags=re.S)
        return send_from_directory(ROOT, "payment.html")

    @app.get("/<path:name>")
    def asset(name):
        if name in {"payment.js", "payment.css"}:
            return send_from_directory(ROOT, name)
        if name in files:
            return send_from_directory(client.parent, name)
        abort(404)

    def owned(invoice_id):
        row = store.owned(invoice_id, session.get("owner"))
        if row is None:
            abort(404)
        return row

    @app.post("/api/invoices")
    def invoice():
        if not session.get("owner"):
            abort(401)
        with store.invoice_lock() as tx:
            row = store.by_owner(tx, session["owner"])
            if row is None:
                if not enabled or not wallet or not content_ready():
                    raise Offline
                row = None
                for _ in range(10000):
                    address, account, minor = allocate_fresh(wallet, store)
                    invoice_id = secrets.token_hex(16)
                    new = dict(id=invoice_id, owner=session["owner"], address=address, account=account,
                               minor=minor, amount=PRICE, created=int(time.time()))
                    try:
                        stored = store.insert(tx, new)
                    except sqlite3.IntegrityError:
                        # Subaddress already stored (local view wallet rebuilt after a restart).
                        if local_view_wallet() and store.by_owner(tx, session["owner"]) is None:
                            continue
                        raise
                    row = stored if isinstance(store, (SheetStore, TursoStore)) else store.by_owner(tx, session["owner"])
                    if (row is None and local_view_wallet() and isinstance(store, TursoStore)
                            and subaddress_taken(store, account, minor, address)):
                        continue  # INSERT OR IGNORE skipped a subaddress another invoice already uses.
                    break
                if row is None or row["owner"] != session["owner"]:
                    raise Offline
            return jsonify(id=row["id"], address=row["address"], amount=row["amount"],
                           paid=bool(row["paid"]))

    @app.get("/api/invoices/<invoice_id>/status")
    def status(invoice_id):
        row = owned(invoice_id)
        if row["paid"]:
            return jsonify(stage="confirmed")
        if not wallet:
            raise Offline
        result = progress(row, wallet.transfers(row))
        if result["stage"] == "confirmed":
            store.mark_paid(invoice_id, int(time.time()),
                            hashlib.sha256(key_for(invoice_id).encode()).hexdigest())
        return jsonify(result)

    @app.get("/api/invoices/<invoice_id>/qr")
    def qr(invoice_id):
        import qrcode
        from qrcode.image.svg import SvgPathFillImage
        address = owned(invoice_id)["address"]
        image = qrcode.make(address, image_factory=SvgPathFillImage)
        output = io.BytesIO()
        image.save(output)
        return app.response_class(output.getvalue(), mimetype="image/svg+xml")

    def authorize(invoice_id):
        session["access"] = invoice_id
        session["expires"] = int(time.time()) + 86400

    @app.post("/api/access/claim")
    def claim():
        invoice_id = request.get_json().get("id")
        if not isinstance(invoice_id, str):
            abort(400)
        if not owned(invoice_id)["paid"]:
            abort(409)
        authorize(invoice_id)
        return jsonify(key=key_for(invoice_id))

    @app.post("/api/access/verify")
    def verify():
        key = request.get_json().get("key")
        if not isinstance(key, str):
            abort(400)
        row = store.paid_by_key_hash(hashlib.sha256(key.strip().encode()).hexdigest())
        if not row:
            abort(401)
        authorize(row["id"])
        return jsonify(ok=True)

    @app.post("/api/logout")
    def logout():
        session.clear()
        return jsonify(ok=True)

    def require_access():
        if session.get("expires", 0) <= time.time():
            abort(401)
        if not store.is_paid(session.get("access")):
            abort(401)

    @app.get("/api/access/session")
    def access_session():
        require_access()
        return jsonify(ok=True)

    if client:
        @app.get(site["endpoint"])
        def content():
            require_access()
            return jsonify({lang: overrides[lang] if overrides[lang] is not None else path.read_text("utf8")
                            for lang, path in protected.items()})

    @app.post("/api/access/recover")
    def recover():
        # Only the original paying browser may recover a lost download.
        row = store.paid_by_owner(session.get("owner"))
        if not row or row["id"] != session.get("access") or session.get("expires", 0) <= time.time():
            abort(401)
        return jsonify(key=key_for(row["id"]))

    return app


def wallet_settings(config):
    options = local_options()
    config = dict(config, address=options.get("address"))
    if config.get("source") != "BasicSwapFresh":
        return config
    try:
        settings = json.loads(Path(options["basicswap"]).read_text("utf-8-sig"))["chainclients"]["monero"]
        if int(settings["walletrpcport"]) != 29998:
            raise Offline("BasicSwap wallet port changed. Check the active configuration.")
        return dict(address=config["address"], port=29998, username=settings["walletrpcuser"],
                    password=settings["walletrpcpassword"])
    except (OSError, KeyError, ValueError, TypeError):
        raise Offline("Unable to read BasicSwapFresh Monero wallet settings.") from None


def hosted_wallet():
    """Wallet and invoice flag from environment variables (hosted mode)."""
    url = env_text("WALLET_RPC_URL")
    config = dict(address=env_text("WALLET_ADDRESS") or None,
                  username=env_text("WALLET_RPC_USER") or None,
                  password=os.environ.get("WALLET_RPC_PASSWORD") or None)
    if url:
        config["url"] = url
    wallet = Wallet(config) if url else None
    return wallet, env_flag("ENABLE_INVOICES") and wallet is not None


def configure(path):
    if Path(local_options().get("basicswap", "")).is_file() and input("Use BasicSwapFresh wallet on port 29998? [Y/n] ").strip().lower() in ("", "y", "yes"):
        config = {"source": "BasicSwapFresh"}
    else:
        print("Use the local Monero wallet RPC login. Never enter a seed or wallet password.")
        port = input("Wallet RPC port on 127.0.0.1 [29998]: ").strip() or "29998"
        if not port.isdecimal():
            sys.exit("Invalid port.")
        config = dict(port=int(port), username=input("RPC username: ").strip(),
                      password=getpass.getpass("RPC password: "))
    try:
        account = Wallet(wallet_settings(config)).account()
    except Offline as error:
        sys.exit(str(error) or "Check the RPC configuration and open wallet.")
    print(f"Verified receiving address in wallet account {account}.")
    if "source" in config:
        print("The server will read the login from BasicSwapFresh at startup.")
    else:
        print("The login will be stored in _private/wallet.json. Keep this folder private.")
    if input("Enable new real 0.01 XMR invoices? Type ENABLE: ") != "ENABLE":
        sys.exit("Setup cancelled. Previous settings retained.")
    config["enable_invoices"] = True
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(config), encoding="utf8")
    temporary.replace(path)


def build_app(reader=True):
    global ENABLED
    """Build the app from local files (local mode) or environment variables (hosted mode)."""
    if hosted_mode():
        manifest = env_text("CLIENT_MANIFEST")
        client = Path(manifest).resolve() if manifest else (ROOT.parent / "payment-client.json")
        if reader and not client.is_file():
            client = None
        state = Path(env_text("STATE_DIR") or (client.parent / "_private" if client else PRIVATE))
        wallet, enabled = hosted_wallet()
        ENABLED = enabled
        return create_app(state, wallet=wallet, enabled=enabled, client=client if reader else None)
    options = local_options()
    state = Path(options.get("state", PRIVATE))
    if not state.is_dir():
        sys.exit("Configured data folder missing. Check _private/settings.json.")
    client = Path(options["client"]) if options.get("client") else None
    config_path = state / "wallet.json"
    if "setup" in sys.argv[1:]:
        configure(config_path)
    config = json.loads(config_path.read_text("utf-8-sig")) if config_path.exists() else {}
    enabled = config.get("enable_invoices") is True
    ENABLED = enabled
    return create_app(state, wallet=Wallet(wallet_settings(config)), enabled=enabled,
                      client=client if reader else None)


_production_app = None
ENABLED = False


def create_production_app():
    """WSGI entrypoint factory. Render: waitress-serve --call server:create_production_app"""
    global _production_app
    if _production_app is None:
        _production_app = build_app(reader=env_text("READER").lower() not in {"0", "false", "no"})
    return _production_app


def wsgi_app(environ, start_response):
    """WSGI callable. Render: waitress-serve server:wsgi_app"""
    return create_production_app()(environ, start_response)


if __name__ == "__main__":
    from waitress import create_server
    import webbrowser
    from threading import Timer

    hosted = hosted_mode()
    PRIVATE.mkdir(exist_ok=True)
    reader = "--reader" in sys.argv
    try:
        app = build_app(reader=reader)
    except Offline as error:
        sys.exit(str(error))
    if hosted:
        port_text = env_text("PORT") or "8787"
        if not port_text.isdecimal() or not 0 < int(port_text) < 65536:
            sys.exit("Invalid PORT.")
        port = int(port_text)
        host = env_text("HOST") or "0.0.0.0"
        origins = public_origins()
        print("Hosted mode. Public origin:", ", ".join(o for o, _ in origins) or "NOT SET (all requests get 403)")
        print("Storage:", "Turso" if env_text("TURSO_DATABASE_URL")
              else "Google Sheet (Apps Script)" if env_text("APPS_SCRIPT_URL") else "SQLite")
    else:
        host, port = "127.0.0.1", 8787
    print("New invoices:", "enabled, wallet check required" if ENABLED else "disabled")
    url = f"http://127.0.0.1:{port}/" + ("" if reader else "pay")
    print("Privacy Payment System:", url, "| Ctrl+C to stop")
    try:
        http = create_server(app, host=host, port=port)
    except OSError:
        sys.exit(f"Port {port} is busy. Stop the old server with Ctrl+C before restarting.")
    if not hosted and "--no-browser" not in sys.argv:
        Timer(1, webbrowser.open, args=[url]).start()
    http.run()
