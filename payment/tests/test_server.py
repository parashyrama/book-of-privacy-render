import base64
import hashlib
import gzip
import json
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import tempfile
import uuid
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import server
from server import SheetStore, SqliteStore, TursoStore

from server import CONFIRMATIONS, Offline, PRICE, Wallet, configure, create_app

BOOK_ADDRESS = "8" + "B" * 94
BASE = "http://127.0.0.1:8787"
CHAPTER = "/api/books/privacy/chapters/8"


class CheckoutTest(unittest.TestCase):
    def setUp(self):
        self.private = Path(tempfile.gettempdir()) / ("book-test-" + uuid.uuid4().hex)
        self.private.mkdir()
        self.addCleanup(self.private.rmdir)
        for name in ("chapter-8-en.html", "chapter-8-bn.html", "book.sqlite3"):
            self.addCleanup((self.private / name).unlink, missing_ok=True)
        for lang in ("en", "bn"):
            (self.private / f"chapter-8-{lang}.html").write_text("private-" + lang)
        self.wallet = Wallet({"address": BOOK_ADDRESS})
        self.address = "8" + "A" * 94
        self.transfers = {}

        def rpc(method, **params):
            if method == "get_address_index":
                return {"index": {"major": 0, "minor": 1 if params["address"] == BOOK_ADDRESS else 2}}
            if method == "create_address":
                return {"address": self.address, "address_index": 2}
            if method == "store":
                return {}
            if method == "get_transfers":
                self.assertEqual(params["subaddr_indices"], [2])
                return self.transfers
            raise AssertionError(method)

        self.wallet.call = Mock(side_effect=rpc)
        self.manifest = self.private / "client.json"
        self.manifest.write_text(json.dumps(dict(page="index.html", endpoint=CHAPTER,
            protected={lang: f"chapter-8-{lang}.html" for lang in ("en", "bn")})))
        page = self.private / "index.html"
        page.write_text("<!--static-only-->demo-api.js<!--/static-only--><!--local:checkout.js-->")
        self.addCleanup(self.manifest.unlink)
        self.addCleanup(page.unlink)
        self.app = create_app(self.private, self.wallet, enabled=True, client=self.manifest)
        self.client = self.app.test_client()
        self.client.get("/", base_url=BASE)

    def post(self, path, **data):
        return self.client.post("/api/" + path, base_url=BASE, json=data, headers={"Origin": BASE})

    def get(self, path):
        return self.client.get(path, base_url=BASE)

    def test_only_listed_public_gallery_images_are_served(self):
        folder = self.private / "Gallery"
        folder.mkdir()
        self.addCleanup(folder.rmdir)
        for name in ("one poster.png", "other.png"):
            image = folder / name
            image.write_bytes(b"poster")
            self.addCleanup(image.unlink)
        site = json.loads(self.manifest.read_text())
        site["assets"] = ["Gallery/one poster.png"]
        self.manifest.write_text(json.dumps(site))
        self.client = create_app(self.private, client=self.manifest).test_client()
        with self.get("/Gallery/one%20poster.png") as response:
            self.assertEqual(response.data, b"poster")
        self.assertEqual(self.get("/Gallery/other.png").status_code, 404)
        for invalid in ("_private/secret.png", "Gallery/../one.png", "Gallery/page.html"):
            site["assets"] = [invalid]
            self.manifest.write_text(json.dumps(site))
            with self.assertRaises(Offline):
                create_app(self.private, client=self.manifest)

    def test_private_files_and_disabled_checkout(self):
        page = self.get("/").text
        self.assertIn("checkout.js", page)
        for text in ["demo-api.js", "Simulation only", BOOK_ADDRESS, "private-en"]:
            self.assertNotIn(text, page)
        for path in ("/_private/wallet.json", "/server.py", "/_private/book.sqlite3", "/demo-api.js"):
            self.assertEqual(self.get(path).status_code, 404)
        self.assertEqual(self.get(CHAPTER).status_code, 401)
        self.assertEqual(self.client.post("/api/invoices", json={}, base_url=BASE).status_code, 403)
        self.client = create_app(self.private, client=self.manifest).test_client()
        self.get("/")
        self.assertEqual(self.post("invoices").status_code, 503)

    def test_unlocks_at_first_confirmation_while_spend_locked(self):
        invoice_id = self.post("invoices").json["id"]
        path = f"/api/invoices/{invoice_id}/status"
        tx = dict(txid="c"*64, amount=PRICE, subaddr_index=dict(major=0, minor=2),
                  address=self.address, confirmations=0, locked=True)
        self.transfers["in"] = [tx]
        detected = self.get(path).json
        self.assertEqual(detected["stage"], "detected")
        self.assertEqual(detected["required"], 1)
        self.assertEqual(self.post("access/claim", id=invoice_id).status_code, 409)
        self.transfers["in"] = [dict(tx, confirmations=1)]
        confirmed = self.get(path).json
        self.assertEqual(confirmed["stage"], "confirmed")
        self.assertEqual(confirmed["required"], 1)
        key = self.post("access/claim", id=invoice_id).json["key"]
        self.assertTrue(key.startswith("BOOK-"))

    def test_payment_recovery_and_claim(self):
        invoice = self.post("invoices", amount=1).json
        self.assertEqual(invoice["amount"], PRICE)
        self.assertEqual(invoice, self.post("invoices").json)
        invoice_id = invoice["id"]
        path = f"/api/invoices/{invoice_id}/status"
        self.assertEqual(self.get(path).json["stage"], "waiting")
        self.assertEqual(self.post("access/claim", id=invoice_id).status_code, 409)
        tx = dict(txid="a"*64, amount=PRICE, subaddr_index=dict(major=0, minor=2),
                  address=self.address, confirmations=CONFIRMATIONS)
        self.transfers["pool"] = [tx]
        self.assertEqual(self.get(path).json["stage"], "detected")
        self.transfers.clear()
        for change in (dict(double_spend_seen=True), dict(address=BOOK_ADDRESS),
                       dict(subaddr_index=dict(major=0, minor=3))):
            self.transfers["in"] = [dict(tx, **change)]
            self.assertEqual(self.get(path).json["stage"], "waiting")
        # Chapter 8 unlocks at the first confirmation, even while the funds are still spend-locked.
        self.transfers["in"] = [dict(tx, confirmations=0)]
        detected = self.get(path).json
        self.assertEqual(detected["stage"], "detected")
        self.assertEqual(detected["required"], 1)
        self.assertEqual(self.post("access/claim", id=invoice_id).status_code, 409)
        # Reset so the later partial-payment checks start from an unpaid invoice.
        self.transfers.clear()
        half = dict(tx, amount=PRICE//2)
        self.transfers["in"] = [half, half]
        self.assertEqual(self.get(path).json["stage"], "insufficient")
        self.transfers["in"].append(dict(half, txid="b"*64))
        self.assertEqual(self.get(path).json["stage"], "confirmed")
        key = self.post("access/claim", id=invoice_id).json["key"]
        self.assertEqual(key, self.post("access/claim", id=invoice_id).json["key"])
        self.assertEqual(key, self.post("access/recover").json["key"])
        self.assertEqual(self.get(CHAPTER).json["bn"], "private-bn")
        self.post("logout")
        self.assertEqual(self.get(CHAPTER).status_code, 401)
        self.client = create_app(self.private, client=self.manifest).test_client()
        self.get("/")
        self.assertEqual(self.get(path).status_code, 404)
        self.assertEqual(self.post("access/claim", id=invoice_id).status_code, 404)
        self.assertEqual(self.post("access/verify", key="DEMO-BOOK-"+"a"*20).status_code, 401)
        self.assertEqual(self.post("access/verify", key=key).status_code, 200)
        self.assertEqual(self.post("access/recover").status_code, 401)
        self.assertEqual(self.get(CHAPTER).json["en"], "private-en")
        with self.client.session_transaction(base_url=BASE) as session:
            session["expires"] = 1
        self.assertEqual(self.get(CHAPTER).status_code, 401)

    def test_rpc_failure(self):
        self.wallet.call.side_effect = Offline
        self.assertEqual(self.post("invoices").status_code, 503)
        self.assertEqual(self.get(CHAPTER).status_code, 401)

    def test_invoice_qr_is_private_and_renderable(self):
        invoice = self.post("invoices").json
        path = f"/api/invoices/{invoice['id']}/qr"
        response = self.get(path)
        self.assertEqual(response.mimetype, "image/svg+xml")
        self.assertIn(b"<path", response.data)
        self.assertIn(b'fill="white"', response.data)
        self.assertEqual(self.app.test_client().get(path, base_url=BASE).status_code, 404)

    def test_setup_saves_only_reference(self):
        source = self.private / "source.json"
        target = self.private / "wallet.json"
        self.addCleanup(source.unlink, missing_ok=True)
        self.addCleanup(target.unlink, missing_ok=True)
        settings = dict(walletrpcport=29998, walletrpcuser="test", walletrpcpassword="example")
        source.write_text(json.dumps({"chainclients": {"monero": settings}}))
        with patch("server.local_options", return_value={"basicswap": str(source), "address": BOOK_ADDRESS}), patch.object(Wallet, "account", return_value=0), patch(
            "builtins.input", side_effect=["", "ENABLE"]
        ):
            configure(target)
        self.assertEqual(json.loads(target.read_text()), {"source": "BasicSwapFresh", "enable_invoices": True})

    def test_standalone_mode_has_no_client_dependency(self):
        self.client = create_app(self.private, self.wallet, enabled=True).test_client()
        with self.get("/") as page:
            self.assertIn("Privacy Payment System", page.text)
        self.assertEqual(self.get(CHAPTER).status_code, 404)
        self.assertEqual(self.get("/checkout.js").status_code, 404)
        with self.get("/payment.js") as script:
            self.assertEqual(script.status_code, 200)
        self.assertEqual(self.get("/api/access/session").status_code, 401)
        self.assertEqual(self.post("invoices").status_code, 200)

HOSTED_ENV = ("RENDER", "PORT", "HOST", "PUBLIC_ORIGIN", "RENDER_EXTERNAL_URL", "CLIENT_MANIFEST",
              "STATE_DIR", "BOOK_SECRET", "APPS_SCRIPT_URL", "APPS_SCRIPT_TOKEN", "WALLET_RPC_URL",
              "WALLET_RPC_USER", "WALLET_RPC_PASSWORD", "WALLET_ADDRESS", "ENABLE_INVOICES",
              "PROTECTED_EN_PATH", "PROTECTED_BN_PATH", "CHAPTER_8_EN_B64", "CHAPTER_8_BN_B64", "READER",
              "TURSO_DATABASE_URL", "TURSO_AUTH_TOKEN", "CF_ACCESS_CLIENT_ID", "CF_ACCESS_CLIENT_SECRET")
PUBLIC = "https://book-of-privacy.onrender.com"
PUBLIC_HOST = "book-of-privacy.onrender.com"
TOKEN = "t" * 40


class FakeAppsScript:
    """In-memory stand-in for apps-script/Code.gs with the same actions and response shapes."""

    def __init__(self, token=TOKEN):
        self.token = token
        self.rows = []
        self.secret = None
        self.actions = []

    def post(self, url, json=None, timeout=None, allow_redirects=True):
        body = dict(json)
        response = Mock()
        response.raise_for_status = Mock()
        self.actions.append(body.get("action"))
        if body.get("token") != self.token:
            response.json = Mock(return_value={"ok": False, "error": "unauthorized"})
            return response
        response.json = Mock(return_value=self.handle(body))
        return response

    @staticmethod
    def clean(row):
        return None if row is None else dict(row)

    def handle(self, req):
        action = req["action"]
        if action == "secret":
            self.secret = self.secret or "ab" * 32
            return {"ok": True, "secret": self.secret}
        if action == "by_owner":
            return {"ok": True, "row": self.clean(next((r for r in self.rows if r["owner"] == req["owner"]), None))}
        if action == "create":
            new = req["row"]
            found = next((r for r in self.rows if r["owner"] == new["owner"]), None)
            if found:
                return {"ok": True, "row": dict(found), "existing": True}
            row = dict(new, paid=None, key_hash=None)
            # Sheets returns numbers; mimic that for created/amount.
            self.rows.append(row)
            return {"ok": True, "row": dict(row)}
        if action == "owned":
            return {"ok": True, "row": self.clean(next(
                (r for r in self.rows if r["id"] == req["id"] and r["owner"] == req["owner"]), None))}
        if action == "get":
            return {"ok": True, "row": self.clean(next((r for r in self.rows if r["id"] == req["id"]), None))}
        if action == "mark_paid":
            row = next(r for r in self.rows if r["id"] == req["id"])
            if row["paid"] is None:
                row.update(paid=req["paid"], key_hash=req["key_hash"])
            return {"ok": True, "row": dict(row)}
        if action == "paid_by_key_hash":
            return {"ok": True, "row": self.clean(next(
                (r for r in self.rows if r["paid"] is not None and r["key_hash"] == req["key_hash"]), None))}
        return {"ok": False, "error": "unknown action"}


class HostedTest(unittest.TestCase):
    def setUp(self):
        self.private = Path(tempfile.gettempdir()) / ("book-hosted-" + uuid.uuid4().hex)
        self.private.mkdir()
        self.addCleanup(self.private.rmdir)
        for name in ("chapter-8-en.html", "chapter-8-bn.html", "book.sqlite3"):
            self.addCleanup((self.private / name).unlink, missing_ok=True)
        for lang in ("en", "bn"):
            (self.private / f"chapter-8-{lang}.html").write_text("private-" + lang)
        self.manifest = self.private / "client.json"
        self.manifest.write_text(json.dumps(dict(page="index.html", endpoint=CHAPTER,
            protected={lang: f"chapter-8-{lang}.html" for lang in ("en", "bn")})))
        page = self.private / "index.html"
        page.write_text("<!--static-only-->demo-api.js<!--/static-only-->"
                        "<!--local:<script src=payment.js></script><script src=checkout.js></script>-->")
        (self.private / "checkout.js").write_text("// checkout")
        for name in ("checkout.js",):
            self.addCleanup((self.private / name).unlink)
        self.addCleanup(self.manifest.unlink)
        self.addCleanup(page.unlink)
        self.wallet = Wallet({"address": BOOK_ADDRESS})
        self.address = "8" + "A" * 94
        self.transfers = {}

        def rpc(method, **params):
            if method == "get_address_index":
                return {"index": {"major": 0, "minor": 1 if params["address"] == BOOK_ADDRESS else 2}}
            if method == "create_address":
                return {"address": self.address, "address_index": 2}
            if method == "store":
                return {}
            if method == "get_transfers":
                return self.transfers
            raise AssertionError(method)

        self.wallet.call = Mock(side_effect=rpc)
        self.env = patch.dict(os.environ, {name: "" for name in HOSTED_ENV})
        self.env.start()
        self.addCleanup(self.env.stop)

    def hosted(self, **env):
        os.environ.update({"PUBLIC_ORIGIN": PUBLIC, **env})

    def app_client(self, store=None):
        app = create_app(self.private, self.wallet, enabled=True, client=self.manifest, store=store)
        client = app.test_client()
        client.get("/", base_url=PUBLIC)
        return app, client

    def test_local_mode_is_unchanged_without_hosted_env(self):
        self.assertFalse(server.hosted_mode())
        app = create_app(self.private, self.wallet, enabled=True, client=self.manifest)
        self.assertIsInstance(server.make_store(self.private), SqliteStore)
        self.assertTrue((self.private / "book.sqlite3").is_file())
        self.assertFalse(app.config.get("SESSION_COOKIE_SECURE"))
        client = app.test_client()
        self.assertEqual(client.get("/", base_url=BASE).status_code, 200)
        self.assertEqual(client.get("/", base_url=PUBLIC).status_code, 403)

    def test_public_origin_host_and_origin_checks(self):
        self.hosted(RENDER="true")
        self.assertTrue(server.hosted_mode())
        app, client = self.app_client()
        self.assertTrue(app.config["SESSION_COOKIE_SECURE"])
        self.assertEqual(client.get("/", base_url=PUBLIC).status_code, 200)
        self.assertEqual(client.get("/", base_url=BASE).status_code, 403)
        self.assertEqual(client.get("/", base_url="https://evil.example").status_code, 403)
        cookie = app.test_client().get("/", base_url=PUBLIC).headers.get("Set-Cookie", "")
        ok = client.post("/api/invoices", base_url=PUBLIC, json={}, headers={"Origin": PUBLIC})
        self.assertEqual(ok.status_code, 200)
        for origin in (BASE, "https://evil.example", None):
            headers = {"Origin": origin} if origin else {}
            self.assertEqual(client.post("/api/invoices", base_url=PUBLIC, json={}, headers=headers).status_code, 403)
        self.assertIn("Secure", cookie)

    def test_proxy_fix_uses_forwarded_host_and_proto(self):
        self.hosted()
        app = create_app(self.private, self.wallet, enabled=True, client=self.manifest)
        client = app.test_client()
        response = client.get("/", base_url="http://10.0.0.5:10000", headers={
            "X-Forwarded-Host": PUBLIC_HOST, "X-Forwarded-Proto": "https"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(client.get("/", base_url="http://10.0.0.5:10000").status_code, 403)

    def test_render_external_url_is_accepted(self):
        os.environ["RENDER_EXTERNAL_URL"] = PUBLIC
        _, client = self.app_client()
        self.assertEqual(client.get("/", base_url=PUBLIC).status_code, 200)

    def test_chapter_from_base64_and_gzip_base64_env(self):
        for lang in ("en", "bn"):
            (self.private / f"chapter-8-{lang}.html").unlink()
        plain = base64.b64encode("<p>env-en</p>".encode()).decode()
        packed = base64.b64encode(gzip.compress("<p>env-bn</p>".encode())).decode()
        self.hosted(CHAPTER_8_EN_B64=plain, CHAPTER_8_BN_B64=packed)
        _, client = self.app_client()
        self.assertEqual(client.get(CHAPTER, base_url=PUBLIC).status_code, 401)
        invoice = client.post("/api/invoices", base_url=PUBLIC, json={}, headers={"Origin": PUBLIC}).json
        self.transfers["in"] = [dict(txid="a" * 64, amount=PRICE, subaddr_index=dict(major=0, minor=2),
                                    address=self.address, confirmations=CONFIRMATIONS)]
        client.get(f"/api/invoices/{invoice['id']}/status", base_url=PUBLIC)
        self.assertEqual(client.post("/api/access/claim", base_url=PUBLIC, json={"id": invoice["id"]},
                                     headers={"Origin": PUBLIC}).status_code, 200)
        content = client.get(CHAPTER, base_url=PUBLIC).json
        self.assertEqual(content, {"en": "<p>env-en</p>", "bn": "<p>env-bn</p>"})
        os.environ["CHAPTER_8_EN_B64"] = "not base64!"
        with self.assertRaises(Offline):
            create_app(self.private, self.wallet, enabled=True, client=self.manifest)

    def test_chapter_from_protected_path_env(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: folder.rmdir())
        for lang in ("en", "bn"):
            (self.private / f"chapter-8-{lang}.html").unlink()
            (folder / f"{lang}.html").write_text("disk-" + lang)
            self.addCleanup((folder / f"{lang}.html").unlink)
        self.hosted(PROTECTED_EN_PATH=str(folder / "en.html"), PROTECTED_BN_PATH=str(folder / "bn.html"))
        create_app(self.private, self.wallet, enabled=True, client=self.manifest)
        os.environ["PROTECTED_BN_PATH"] = str(folder / "missing.html")
        with self.assertRaises(Offline):
            create_app(self.private, self.wallet, enabled=True, client=self.manifest)

    def test_missing_chapter_without_override_still_fails(self):
        (self.private / "chapter-8-en.html").unlink()
        with self.assertRaises(Offline):
            create_app(self.private, self.wallet, enabled=True, client=self.manifest)

    def test_wallet_rpc_url_and_env_wallet(self):
        os.environ.update(WALLET_RPC_URL="https://wallet.example/json_rpc", WALLET_RPC_USER="u",
                          WALLET_RPC_PASSWORD="p", WALLET_ADDRESS=BOOK_ADDRESS, ENABLE_INVOICES="true")
        wallet, enabled = server.hosted_wallet()
        self.assertTrue(enabled)
        self.assertEqual(wallet.address, BOOK_ADDRESS)
        response = Mock(status_code=200)
        response.json.return_value = {"result": {"index": {"major": 0}}}
        with patch("server.requests.Session") as session_cls:
            session_cls.return_value.__enter__.return_value.post.return_value = response
            wallet.account()
            url = session_cls.return_value.__enter__.return_value.post.call_args[0][0]
        self.assertEqual(url, "https://wallet.example/json_rpc")
        self.assertEqual(Wallet({"port": 29998}).endpoint(), "http://127.0.0.1:29998/json_rpc")
        with self.assertRaises(Offline):
            Wallet({"url": "ftp://bad"}).endpoint()
        os.environ["ENABLE_INVOICES"] = "false"
        self.assertFalse(server.hosted_wallet()[1])
        os.environ["WALLET_RPC_URL"] = ""
        self.assertEqual(server.hosted_wallet(), (None, False))

    def test_book_secret_env_keeps_keys_stable_across_restarts(self):
        first = create_app(self.private, self.wallet, enabled=True, client=self.manifest)
        (self.private / "book.sqlite3").unlink()
        second = create_app(self.private, self.wallet, enabled=True, client=self.manifest)
        self.assertNotEqual(first.secret_key, second.secret_key)
        os.environ["BOOK_SECRET"] = "stable-secret-value"
        a = create_app(self.private, self.wallet, enabled=True, client=self.manifest)
        (self.private / "book.sqlite3").unlink()
        b = create_app(self.private, self.wallet, enabled=True, client=self.manifest)
        self.assertEqual(a.secret_key, b.secret_key)

    def test_google_sheet_storage_full_purchase_flow(self):
        fake = FakeAppsScript()
        self.hosted(APPS_SCRIPT_URL="https://script.google.com/macros/s/example/exec", APPS_SCRIPT_TOKEN=TOKEN,
                    BOOK_SECRET="sheet-secret")
        with patch.object(SheetStore, "__init__", lambda store, url, token: (
                setattr(store, "url", url), setattr(store, "token", token), setattr(store, "timeout", 5)) and None):
            pass
        with patch("server.requests.Session") as session_cls:
            session_cls.return_value.__enter__.return_value.post.side_effect = fake.post
            store = SheetStore("https://script.google.com/macros/s/example/exec", TOKEN)
            app, client = self.app_client(store=store)
            self.assertFalse((self.private / "book.sqlite3").exists())
            self.assertEqual(client.get(CHAPTER, base_url=PUBLIC).status_code, 401)

            invoice = client.post("/api/invoices", base_url=PUBLIC, json={}, headers={"Origin": PUBLIC}).json
            self.assertEqual(invoice["amount"], PRICE)
            again = client.post("/api/invoices", base_url=PUBLIC, json={}, headers={"Origin": PUBLIC}).json
            self.assertEqual(invoice, again)
            self.assertEqual(len(fake.rows), 1)
            invoice_id = invoice["id"]
            path = f"/api/invoices/{invoice_id}/status"
            self.assertEqual(client.get(path, base_url=PUBLIC).json["stage"], "waiting")
            self.assertEqual(client.post("/api/access/claim", base_url=PUBLIC, json={"id": invoice_id},
                                         headers={"Origin": PUBLIC}).status_code, 409)
            self.assertEqual(client.get(f"/api/invoices/{invoice_id}/qr", base_url=PUBLIC).status_code, 200)

            self.transfers["in"] = [dict(txid="a" * 64, amount=PRICE, subaddr_index=dict(major=0, minor=2),
                                        address=self.address, confirmations=CONFIRMATIONS)]
            self.assertEqual(client.get(path, base_url=PUBLIC).json["stage"], "confirmed")
            self.assertIsNotNone(fake.rows[0]["paid"])
            self.assertEqual(client.get(path, base_url=PUBLIC).json, {"stage": "confirmed"})

            key = client.post("/api/access/claim", base_url=PUBLIC, json={"id": invoice_id},
                              headers={"Origin": PUBLIC}).json["key"]
            self.assertEqual(key, client.post("/api/access/recover", base_url=PUBLIC, json={},
                                              headers={"Origin": PUBLIC}).json["key"])
            self.assertEqual(client.get(CHAPTER, base_url=PUBLIC).json, {"en": "private-en", "bn": "private-bn"})
            client.post("/api/logout", base_url=PUBLIC, json={}, headers={"Origin": PUBLIC})
            self.assertEqual(client.get(CHAPTER, base_url=PUBLIC).status_code, 401)

            other = app.test_client()
            other.get("/", base_url=PUBLIC)
            self.assertEqual(other.get(path, base_url=PUBLIC).status_code, 404)
            self.assertEqual(other.post("/api/access/verify", base_url=PUBLIC, json={"key": "BOOK-" + "0" * 64},
                                        headers={"Origin": PUBLIC}).status_code, 401)
            self.assertEqual(other.post("/api/access/verify", base_url=PUBLIC, json={"key": key},
                                        headers={"Origin": PUBLIC}).status_code, 200)
            self.assertEqual(other.get(CHAPTER, base_url=PUBLIC).json["bn"], "private-bn")
            self.assertEqual(other.post("/api/access/recover", base_url=PUBLIC, json={},
                                        headers={"Origin": PUBLIC}).status_code, 401)

            # Restart with the same BOOK_SECRET: the key still verifies.
            restarted = create_app(self.private, self.wallet, enabled=True, client=self.manifest, store=store)
            fresh = restarted.test_client()
            fresh.get("/", base_url=PUBLIC)
            self.assertEqual(fresh.post("/api/access/verify", base_url=PUBLIC, json={"key": key},
                                        headers={"Origin": PUBLIC}).status_code, 200)
        self.assertIn("create", fake.actions)
        self.assertIn("mark_paid", fake.actions)
        self.assertIn("paid_by_key_hash", fake.actions)

    def test_sheet_secret_used_when_book_secret_missing(self):
        fake = FakeAppsScript()
        store = SheetStore.__new__(SheetStore)
        store.url, store.token, store.timeout = "https://script.google.com/x", TOKEN, 5
        with patch("server.requests.Session") as session_cls:
            session_cls.return_value.__enter__.return_value.post.side_effect = fake.post
            a = create_app(self.private, store=store)
            b = create_app(self.private, store=store)
        self.assertEqual(a.secret_key, b.secret_key)
        self.assertIn("secret", fake.actions)

    def test_sheet_rejects_wrong_token_and_bad_url(self):
        fake = FakeAppsScript()
        store = SheetStore.__new__(SheetStore)
        store.url, store.token, store.timeout = "https://script.google.com/x", "wrong" * 8, 5
        with patch("server.requests.Session") as session_cls:
            session_cls.return_value.__enter__.return_value.post.side_effect = fake.post
            with self.assertRaises(Offline):
                store.secret()
        with self.assertRaises(Offline):
            SheetStore("http://insecure.example/exec", TOKEN)
        with self.assertRaises(Offline):
            SheetStore("https://script.google.com/x", "short")

    def test_make_store_selects_sheet_only_with_apps_script_url(self):
        self.assertIsInstance(server.make_store(self.private), SqliteStore)
        os.environ.update(APPS_SCRIPT_URL="https://script.google.com/macros/s/x/exec", APPS_SCRIPT_TOKEN=TOKEN)
        self.assertIsInstance(server.make_store(self.private), SheetStore)

TURSO_TOKEN = "turso-test-token"


class MockTurso:
    """Local HTTP server speaking Turso's Hrana /v2/pipeline format over an in-memory SQLite DB."""

    def __init__(self, token=TURSO_TOKEN):
        self.token = token
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.lock = threading.Lock()
        self.requests = 0
        self.seen_args = []
        mock = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(length) or b"{}")
                mock.requests += 1
                if self.path != "/v2/pipeline":
                    return self.reply(404, {"error": "not found"})
                if self.headers.get("Authorization") != "Bearer " + mock.token:
                    return self.reply(401, {"error": "unauthorized"})
                results = []
                for item in body.get("requests", []):
                    if item.get("type") == "close":
                        results.append({"type": "ok", "response": {"type": "close"}})
                        continue
                    stmt = item["stmt"]
                    args = []
                    for arg in stmt.get("args", []):
                        mock.seen_args.append(arg)
                        if arg["type"] == "integer":
                            assert isinstance(arg["value"], str), "integer args must be strings"
                            args.append(int(arg["value"]))
                        elif arg["type"] == "null":
                            args.append(None)
                        else:
                            args.append(arg["value"])
                    try:
                        with mock.lock:
                            cursor = mock.db.execute(stmt["sql"], args)
                            rows = cursor.fetchall()
                            names = [d[0] for d in cursor.description] if cursor.description else []
                            mock.db.commit()
                    except sqlite3.Error as error:
                        results.append({"type": "error", "error": {"message": str(error)}})
                        continue

                    def cell(value):
                        if value is None:
                            return {"type": "null"}
                        if isinstance(value, int):
                            return {"type": "integer", "value": str(value)}
                        return {"type": "text", "value": str(value)}

                    results.append({"type": "ok", "response": {"type": "execute", "result": {
                        "cols": [{"name": n, "decltype": None} for n in names],
                        "rows": [[cell(v) for v in row] for row in rows],
                        "affected_row_count": max(cursor.rowcount, 0)}}})
                self.reply(200, {"baton": None, "base_url": None, "results": results})

            def reply(self, status, payload):
                data = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.db.close()

    def invoices(self):
        with self.lock:
            cursor = self.db.execute("SELECT * FROM invoices")
            names = [d[0] for d in cursor.description]
            return [dict(zip(names, row)) for row in cursor.fetchall()]


class TursoTest(unittest.TestCase):
    """Reuses the hosted fixtures without re-running HostedTest's own tests."""
    hosted = HostedTest.hosted

    def setUp(self):
        HostedTest.setUp(self)
        self.turso = MockTurso()
        self.addCleanup(self.turso.close)

    def test_libsql_url_normalization_and_schema(self):
        store = TursoStore(self.turso.url, TURSO_TOKEN)
        self.assertEqual(store.url, self.turso.url)
        self.assertEqual(TursoStore.SCHEMA[0].count("NOT NULL") > 0, True)
        tables = {row[0] for row in self.turso.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({"invoices", "settings"} <= tables)
        columns = [row[1] for row in self.turso.db.execute("PRAGMA table_info(invoices)")]
        self.assertEqual(columns, ["id", "owner", "address", "account", "minor", "amount", "created", "paid", "key_hash"])
        # libsql:// and wss:// become https://, and the endpoint is /v2/pipeline.
        for scheme in ("libsql", "wss"):
            with patch.object(TursoStore, "batch", return_value=[]):
                converted = TursoStore(f"{scheme}://book-privacy-sushen.turso.io", TURSO_TOKEN)
            self.assertEqual(converted.url, "https://book-privacy-sushen.turso.io")
            self.assertEqual(converted.endpoint, "https://book-privacy-sushen.turso.io/v2/pipeline")
        with patch.object(TursoStore, "batch", return_value=[]):
            self.assertEqual(TursoStore("https://x.turso.io/", TURSO_TOKEN).endpoint,
                             "https://x.turso.io/v2/pipeline")
        for bad in ("http://db.example.com", "ftp://x", "libsql://"):
            with self.assertRaises(Offline):
                TursoStore(bad, TURSO_TOKEN)
        with self.assertRaises(Offline):
            TursoStore(self.turso.url, "")

    def test_bad_token_is_rejected(self):
        with self.assertRaises(Offline):
            TursoStore(self.turso.url, "wrong-token")
        self.hosted(TURSO_DATABASE_URL=self.turso.url, TURSO_AUTH_TOKEN="wrong-token")
        with self.assertRaises(Offline):
            create_app(self.private, self.wallet, enabled=True, client=self.manifest)

    def test_make_store_priority_turso_then_sheet_then_sqlite(self):
        self.assertIsInstance(server.make_store(self.private), SqliteStore)
        os.environ.update(APPS_SCRIPT_URL="https://script.google.com/macros/s/x/exec", APPS_SCRIPT_TOKEN=TOKEN)
        self.assertIsInstance(server.make_store(self.private), SheetStore)
        os.environ.update(TURSO_DATABASE_URL=self.turso.url, TURSO_AUTH_TOKEN=TURSO_TOKEN)
        self.assertIsInstance(server.make_store(self.private), TursoStore)

    def test_turso_full_checkout_flow(self):
        self.hosted(TURSO_DATABASE_URL=self.turso.url, TURSO_AUTH_TOKEN=TURSO_TOKEN, BOOK_SECRET="turso-secret")
        app = create_app(self.private, self.wallet, enabled=True, client=self.manifest)
        self.assertFalse((self.private / "book.sqlite3").exists())
        client = app.test_client()
        client.get("/", base_url=PUBLIC)
        self.assertEqual(client.get(CHAPTER, base_url=PUBLIC).status_code, 401)

        def post(path, target=client, **data):
            return target.post("/api/" + path, base_url=PUBLIC, json=data, headers={"Origin": PUBLIC})

        invoice = post("invoices").json
        self.assertEqual(invoice["amount"], PRICE)
        self.assertFalse(invoice["paid"])
        self.assertEqual(invoice, post("invoices").json)
        rows = self.turso.invoices()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["paid"], 0)
        self.assertEqual(rows[0]["amount"], PRICE)
        self.assertTrue(any(a["type"] == "integer" and isinstance(a["value"], str) for a in self.turso.seen_args))
        invoice_id = invoice["id"]
        status = f"/api/invoices/{invoice_id}/status"
        self.assertEqual(client.get(status, base_url=PUBLIC).json["stage"], "waiting")
        self.assertEqual(post("access/claim", id=invoice_id).status_code, 409)
        self.assertEqual(client.get(f"/api/invoices/{invoice_id}/qr", base_url=PUBLIC).status_code, 200)

        self.assertEqual(CONFIRMATIONS, 1)
        tx = dict(txid="a" * 64, amount=PRICE, subaddr_index=dict(major=0, minor=2),
                  address=self.address, confirmations=0)
        self.transfers["in"] = [tx]
        self.assertEqual(client.get(status, base_url=PUBLIC).json["stage"], "detected")
        self.transfers["in"] = [dict(tx, confirmations=CONFIRMATIONS, locked=True)]
        self.assertEqual(client.get(status, base_url=PUBLIC).json["stage"], "confirmed")
        self.assertEqual(self.turso.invoices()[0]["paid"] > 0, True)
        self.assertEqual(client.get(status, base_url=PUBLIC).json, {"stage": "confirmed"})
        self.assertTrue(post("invoices").json["paid"])

        key = post("access/claim", id=invoice_id).json["key"]
        self.assertTrue(key.startswith("BOOK-"))
        self.assertEqual(key, post("access/claim", id=invoice_id).json["key"])
        self.assertEqual(key, post("access/recover").json["key"])
        self.assertEqual(self.turso.invoices()[0]["key_hash"], hashlib.sha256(key.encode()).hexdigest())
        self.assertEqual(client.get(CHAPTER, base_url=PUBLIC).json, {"en": "private-en", "bn": "private-bn"})
        self.assertEqual(client.get("/api/access/session", base_url=PUBLIC).status_code, 200)
        post("logout")
        self.assertEqual(client.get(CHAPTER, base_url=PUBLIC).status_code, 401)

        # Another browser unlocks with the Book Key; restart keeps the key valid.
        restarted = create_app(self.private, self.wallet, enabled=True, client=self.manifest)
        other = restarted.test_client()
        other.get("/", base_url=PUBLIC)
        self.assertEqual(other.get(status, base_url=PUBLIC).status_code, 404)
        self.assertEqual(post("access/verify", target=other, key="BOOK-" + "0" * 64).status_code, 401)
        self.assertEqual(post("access/verify", target=other, key=key).status_code, 200)
        self.assertEqual(other.get(CHAPTER, base_url=PUBLIC).json, {"en": "private-en", "bn": "private-bn"})
        self.assertEqual(post("access/recover", target=other).status_code, 401)

    def test_turso_secret_persists_without_book_secret(self):
        self.hosted(TURSO_DATABASE_URL=self.turso.url, TURSO_AUTH_TOKEN=TURSO_TOKEN)
        a = create_app(self.private, self.wallet, enabled=True, client=self.manifest)
        b = create_app(self.private, self.wallet, enabled=True, client=self.manifest)
        self.assertEqual(a.secret_key, b.secret_key)
        stored = self.turso.db.execute("SELECT value FROM settings WHERE key='secret'").fetchone()[0]
        self.assertRegex(stored, r"^[0-9a-f]{64}$")

    def test_turso_one_invoice_per_owner_is_enforced(self):
        store = TursoStore(self.turso.url, TURSO_TOKEN)
        first = store.insert(None, dict(id="1" * 32, owner="o" * 32, address="8" + "C" * 94,
                                        account=0, minor=2, amount=PRICE, created=1))
        second = store.insert(None, dict(id="2" * 32, owner="o" * 32, address="8" + "D" * 94,
                                         account=0, minor=3, amount=PRICE, created=2))
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(len(self.turso.invoices()), 1)
        self.assertIsNone(first["paid"])
        self.assertFalse(store.is_paid("1" * 32))
        self.assertIsNone(store.paid_by_key_hash(""))


class CloudflareAccessTest(unittest.TestCase):
    def rpc_call(self, env):
        response = Mock(status_code=200)
        response.json.return_value = {"result": {"index": {"major": 0}}}
        wallet = Wallet({"url": "https://monero-rpc.example.com/json_rpc", "username": "u",
                         "password": "p", "address": BOOK_ADDRESS})
        with patch.dict(os.environ, env), patch("server.requests.Session") as session_cls:
            post = session_cls.return_value.__enter__.return_value.post
            post.return_value = response
            wallet.account()
            return post.call_args

    def test_service_token_headers_sent_with_digest_auth(self):
        call = self.rpc_call({"CF_ACCESS_CLIENT_ID": "id.access", "CF_ACCESS_CLIENT_SECRET": "secret"})
        self.assertEqual(call.args[0], "https://monero-rpc.example.com/json_rpc")
        self.assertEqual(call.kwargs["headers"], {"CF-Access-Client-Id": "id.access",
                                                 "CF-Access-Client-Secret": "secret"})
        self.assertIsInstance(call.kwargs["auth"], server.HTTPDigestAuth)
        self.assertFalse(call.kwargs["allow_redirects"])

    def test_no_headers_unless_both_values_are_set(self):
        for env in ({}, {"CF_ACCESS_CLIENT_ID": "id.access"}, {"CF_ACCESS_CLIENT_SECRET": "secret"}):
            env = {"CF_ACCESS_CLIENT_ID": "", "CF_ACCESS_CLIENT_SECRET": "", **env}
            self.assertIsNone(self.rpc_call(env).kwargs["headers"])

    def test_local_wallet_call_unchanged(self):
        response = Mock(status_code=200)
        response.json.return_value = {"result": {}}
        wallet = Wallet({"port": 29998, "username": "u", "password": "p"})
        with patch.dict(os.environ, {"CF_ACCESS_CLIENT_ID": "", "CF_ACCESS_CLIENT_SECRET": ""}), \
                patch("server.requests.Session") as session_cls:
            post = session_cls.return_value.__enter__.return_value.post
            post.return_value = response
            wallet.call("store")
        self.assertEqual(post.call_args.args[0], "http://127.0.0.1:29998/json_rpc")
        self.assertIsNone(post.call_args.kwargs["headers"])

