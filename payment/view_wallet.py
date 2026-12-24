"""Run a view-only Monero wallet (monero-wallet-rpc + public remote node) inside Render.

Used by payment/render_start.py. Only three wallet secrets are ever read: the primary
address (MONERO_PRIMARY_ADDRESS), the private view key (MONERO_VIEW_KEY) and the restore
height (MONERO_RESTORE_HEIGHT). A view key can see incoming payments and create
subaddresses, but can never spend. Nothing secret is printed or logged.

Render Free has an ephemeral disk, so /tmp/view_wallet is rebuilt from those env vars on
every restart and the wallet forgets which subaddresses it already handed out (the next
create_address returns index 1 again). Turso still remembers every invoice's
(account, minor), so before the web server starts accepting invoices the wallet is warmed
up: subaddresses are created until the wallet's highest minor index is >= the highest
minor stored in Turso. payment/server.py also refuses to hand out a stored
(account, minor) again, which covers Turso being unreachable during startup.
"""
from __future__ import annotations

import os
import re
import secrets
import signal
import subprocess
import threading
import time
from pathlib import Path

import requests
from requests.auth import HTTPDigestAuth

RPC_HOST = "127.0.0.1"
RPC_PORT = 18083
WALLET_DIR = Path(os.environ.get("VIEW_WALLET_DIR", "/tmp/view_wallet"))
WALLET_NAME = "view"
DEFAULT_NODES = (
    "xmr-node.cakewallet.com:18081",
    "nodes.hashvault.pro:18081",
    "node.sethforprivacy.com:18089",
)
DEFAULT_BINARY = Path(__file__).resolve().parent / "bin" / "monero-wallet-rpc"
ADDRESS_RE = re.compile(r"4[1-9A-HJ-NP-Za-km-z]{94}")
VIEWKEY_RE = re.compile(r"[0-9a-fA-F]{64}")
WARMUP_LIMIT = 20000


def log(message):
    print(f"[view-wallet] {message}", flush=True)


def env_text(name):
    return os.environ.get(name, "").strip()


def view_wallet_configured():
    return bool(env_text("MONERO_PRIMARY_ADDRESS") or env_text("MONERO_VIEW_KEY"))


def validate_config():
    """Return (address, viewkey, restore_height) or raise ValueError with a non-secret reason."""
    address = env_text("MONERO_PRIMARY_ADDRESS")
    viewkey = env_text("MONERO_VIEW_KEY")
    height = env_text("MONERO_RESTORE_HEIGHT")
    if not ADDRESS_RE.fullmatch(address):
        raise ValueError("MONERO_PRIMARY_ADDRESS must be a 95-character mainnet primary address starting with 4.")
    if not VIEWKEY_RE.fullmatch(viewkey) or viewkey == "0" * 64:
        raise ValueError("MONERO_VIEW_KEY must be the 64-character hex private view key.")
    if not height.isdecimal():
        raise ValueError("MONERO_RESTORE_HEIGHT must be a block height (set it before the first invoice).")
    return address, viewkey.lower(), int(height)


def node_list():
    nodes = []
    for name in ("MONERO_REMOTE_NODE", "MONERO_NODE", "MONERO_NODE_FALLBACKS"):
        for item in re.split(r"[,\s]+", env_text(name)):
            item = re.sub(r"^https?://", "", item.strip()).rstrip("/")
            if item and item not in nodes:
                nodes.append(item)
    for item in DEFAULT_NODES:
        if item not in nodes:
            nodes.append(item)
    return nodes


def node_scheme(node):
    return "https" if node.endswith(":443") else "http"


def probe_node(node, timeout=8):
    """Return the node height if it is a synced mainnet node, else None."""
    try:
        r = requests.get(f"{node_scheme(node)}://{node}/get_info", timeout=timeout)
        info = r.json()
        if r.ok and info.get("nettype") == "mainnet" and info.get("synchronized", True) and isinstance(info.get("height"), int):
            return info["height"]
    except (requests.RequestException, ValueError):
        pass
    return None


def pick_node(exclude=()):
    nodes = node_list()
    for node in nodes:
        if node in exclude:
            continue
        height = probe_node(node)
        if height:
            return node, height
    for node in nodes:  # everything excluded or probing failed: try excluded ones anyway
        height = probe_node(node)
        if height:
            return node, height
    return None, None


class RpcError(Exception):
    pass


class Rpc:
    def __init__(self, user, password, port=RPC_PORT):
        self.auth = HTTPDigestAuth(user, password)
        self.url = f"http://{RPC_HOST}:{port}/json_rpc"

    def __call__(self, method, timeout=120, **params):
        try:
            r = requests.post(self.url, json={"jsonrpc": "2.0", "id": "view", "method": method, "params": params},
                              auth=self.auth, timeout=timeout)
            payload = r.json()
        except (requests.RequestException, ValueError):
            raise RpcError(f"{method}: wallet RPC unreachable") from None
        if not isinstance(payload, dict) or "error" in payload:
            code = (payload.get("error") or {}).get("code") if isinstance(payload, dict) else None
            raise RpcError(f"{method}: RPC error {code}")
        return payload.get("result") or {}


class ViewWallet:
    def __init__(self):
        self.address, self.viewkey, self.restore_height = validate_config()
        self.binary = Path(env_text("MONERO_WALLET_RPC_BIN") or DEFAULT_BINARY)
        self.user = "book"
        self.password = secrets.token_hex(24)
        self.wallet_password = secrets.token_hex(24)
        self.rpc = Rpc(self.user, self.password)
        self.process = None
        self.node = None
        self.lock = threading.Lock()
        self.stopping = threading.Event()

    # ------------------------------------------------------------- process
    def spawn(self, node):
        WALLET_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.chmod(WALLET_DIR, 0o700)
        cmd = [str(self.binary), "--wallet-dir", str(WALLET_DIR),
               "--rpc-bind-ip", RPC_HOST, "--rpc-bind-port", str(RPC_PORT),
               "--rpc-login", f"{self.user}:{self.password}",
               "--daemon-address", node, "--trusted-daemon",
               "--no-initial-sync", "--max-concurrency", "1",
               "--shared-ringdb-dir", str(WALLET_DIR / "ringdb"),
               "--log-file", str(WALLET_DIR / "monero-wallet-rpc.log"), "--log-level", "0",
               "--non-interactive"]
        if node_scheme(node) == "https":
            cmd += ["--daemon-ssl", "enabled"]
        self.process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.time() + 60
        while time.time() < deadline:
            if self.process.poll() is not None:
                raise RpcError("monero-wallet-rpc exited during startup")
            try:
                self.rpc("get_version", timeout=5)
                return
            except RpcError:
                time.sleep(0.5)
        raise RpcError("monero-wallet-rpc did not start in time")

    def stop_process(self):
        p = self.process
        if p is None or p.poll() is not None:
            return
        try:
            self.rpc("stop_wallet", timeout=20)
            p.wait(30)
        except Exception:
            p.terminate()
            try:
                p.wait(15)
            except subprocess.TimeoutExpired:
                p.kill()

    def open_or_create(self):
        keys = WALLET_DIR / (WALLET_NAME + ".keys")
        if keys.is_file():
            try:
                self.rpc("open_wallet", filename=WALLET_NAME, password=self.wallet_password)
                if self.rpc("get_address", account_index=0).get("address") == self.address:
                    return "opened"
            except RpcError:
                pass
            self.rpc_close()
        for suffix in ("", ".keys", ".address.txt"):
            try:
                (WALLET_DIR / (WALLET_NAME + suffix)).unlink()
            except FileNotFoundError:
                pass
        self.rpc("generate_from_keys", filename=WALLET_NAME, address=self.address, viewkey=self.viewkey,
                 password=self.wallet_password, restore_height=self.restore_height, language="English",
                 timeout=300)
        if self.rpc("get_address", account_index=0).get("address") != self.address:
            raise RpcError("view-only wallet address does not match MONERO_PRIMARY_ADDRESS")
        return "created"

    def rpc_close(self):
        try:
            self.rpc("close_wallet", timeout=30)
        except RpcError:
            pass

    # ------------------------------------------------------------- warmup
    def highest_minor(self, account=0):
        result = self.rpc("get_address", account_index=account)
        minors = [a.get("address_index") for a in result.get("addresses", []) if isinstance(a.get("address_index"), int)]
        return max(minors) if minors else 0

    def warm_up_to(self, target, account=0):
        """Create subaddresses until the wallet knows every minor index <= target."""
        created = 0
        current = self.highest_minor(account)
        while current < target and created < WARMUP_LIMIT:
            index = self.rpc("create_address", account_index=account).get("address_index")
            if not isinstance(index, int) or index <= current:
                raise RpcError("create_address did not advance the subaddress index")
            current = index
            created += 1
        if created:
            self.rpc("store")
        return current, created

    # ------------------------------------------------------------- lifecycle
    def start(self):
        if not self.binary.is_file():
            raise RpcError("monero-wallet-rpc binary is missing (build step did not install it)")
        node, height = pick_node()
        if not node:
            node = node_list()[0]
            log("no remote node answered /get_info; trying " + node)
        self.node = node
        self.spawn(node)
        state = self.open_or_create()
        log(f"view-only wallet {state} on {node} (remote height {height}), restore height {self.restore_height}")

    def refresh(self):
        try:
            self.rpc("refresh", timeout=600)
        except RpcError as error:
            log(f"refresh failed: {error}")
            return False
        return True

    def healthy(self):
        if self.process is None or self.process.poll() is not None:
            return False
        try:
            self.rpc("get_height", timeout=20)
            return True
        except RpcError:
            return False

    def restart(self, reason, switch_node=False):
        with self.lock:
            log(f"restarting wallet RPC: {reason}")
            self.stop_process()
            node = self.node
            if switch_node:
                node, _ = pick_node(exclude=(self.node,))
                node = node or self.node
            self.node = node
            self.spawn(node)
            self.open_or_create()
            log(f"wallet RPC back on {node}")
        return node

    def supervise(self, warm_targets, interval=60):
        failures = 0
        while not self.stopping.wait(interval):
            if self.healthy():
                failures = 0
                continue
            failures += 1
            try:
                self.restart("wallet RPC or remote node not responding", switch_node=failures >= 2)
                for account, target in warm_targets().items():
                    with self.lock:
                        self.warm_up_to(target, account)
            except Exception as error:
                log(f"restart failed: {type(error).__name__}: {error}")

    def export_env(self):
        os.environ["WALLET_RPC_URL"] = f"http://{RPC_HOST}:{RPC_PORT}/json_rpc"
        os.environ["WALLET_RPC_USER"] = self.user
        os.environ["WALLET_RPC_PASSWORD"] = self.password
        os.environ["WALLET_ADDRESS"] = self.address
        os.environ["WALLET_RPC_LOCAL_VIEW"] = "1"
        if not env_text("ENABLE_INVOICES"):
            os.environ["ENABLE_INVOICES"] = "true"


def stored_max_minors(store):
    """{account: max(minor)} for invoices already stored (Turso/SQLite/Sheets)."""
    rows = []
    if hasattr(store, "query"):
        rows = store.query("SELECT account, MAX(minor) AS minor FROM invoices GROUP BY account")
    elif hasattr(store, "connect"):
        from contextlib import closing
        with closing(store.connect()) as db:
            rows = [dict(r) for r in db.execute(
                "SELECT account, MAX(minor) AS minor FROM invoices GROUP BY account").fetchall()]
    elif hasattr(store, "call"):
        rows = store.call("list").get("rows", []) or []
    result = {}
    for row in rows:
        try:
            account, minor = int(row.get("account")), int(row.get("minor"))
        except (TypeError, ValueError, AttributeError):
            continue
        result[account] = max(result.get(account, 0), minor)
    return result
