"""Tests for the Render view-only wallet launcher and subaddress collision protection."""
from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
import unittest
import uuid
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import server  # noqa: E402
import view_wallet  # noqa: E402
import render_start  # noqa: E402
from server import Offline, PRICE, SqliteStore, TursoStore, create_app  # noqa: E402

PRIMARY = "4" + "A" * 94
VIEWKEY = "a" * 64
ENV_NAMES = ("MONERO_PRIMARY_ADDRESS", "MONERO_VIEW_KEY", "MONERO_RESTORE_HEIGHT", "MONERO_NODE",
             "MONERO_NODE_FALLBACKS", "WALLET_RPC_LOCAL_VIEW", "WALLET_RPC_URL", "ENABLE_INVOICES")


class EnvMixin:
    def clear_env(self):
        patcher = patch.dict(os.environ, {}, clear=False)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in ENV_NAMES:
            os.environ.pop(name, None)


class ConfigTests(EnvMixin, unittest.TestCase):
    def setUp(self):
        self.clear_env()

    def test_unset_means_not_configured(self):
        self.assertFalse(view_wallet.view_wallet_configured())
        self.assertIsNone(render_start.start_view_wallet())
        self.assertNotIn("WALLET_RPC_LOCAL_VIEW", os.environ)

    def test_valid_config(self):
        os.environ.update(MONERO_PRIMARY_ADDRESS=PRIMARY, MONERO_VIEW_KEY=VIEWKEY.upper(),
                          MONERO_RESTORE_HEIGHT="3800000")
        self.assertEqual(view_wallet.validate_config(), (PRIMARY, VIEWKEY, 3800000))

    def test_invalid_config_rejected(self):
        for env in (
            dict(MONERO_PRIMARY_ADDRESS="8" + "A" * 94, MONERO_VIEW_KEY=VIEWKEY, MONERO_RESTORE_HEIGHT="1"),
            dict(MONERO_PRIMARY_ADDRESS=PRIMARY, MONERO_VIEW_KEY="xyz", MONERO_RESTORE_HEIGHT="1"),
            dict(MONERO_PRIMARY_ADDRESS=PRIMARY, MONERO_VIEW_KEY="0" * 64, MONERO_RESTORE_HEIGHT="1"),
            dict(MONERO_PRIMARY_ADDRESS=PRIMARY, MONERO_VIEW_KEY=VIEWKEY, MONERO_RESTORE_HEIGHT=""),
        ):
            with patch.dict(os.environ, env):
                with self.assertRaises(ValueError):
                    view_wallet.validate_config()
                self.assertIsNone(render_start.start_view_wallet())

    def test_node_list_primary_then_fallbacks(self):
        os.environ.update(MONERO_NODE="https://my.node:18081/", MONERO_NODE_FALLBACKS="a.node:18081, b.node:18089")
        nodes = view_wallet.node_list()
        self.assertEqual(nodes[:3], ["my.node:18081", "a.node:18081", "b.node:18089"])
        for default in view_wallet.DEFAULT_NODES:
            self.assertIn(default, nodes)
        self.assertEqual(len(nodes), len(set(nodes)))


class FakeRpcWallet:
    """Mimics a view-only wallet rebuilt from keys: subaddresses start again at minor 1."""

    def __init__(self):
        self.highest = 0
        self.created = []

    def __call__(self, method, timeout=120, **params):
        if method == "get_address":
            return {"addresses": [{"address_index": i} for i in range(self.highest + 1)]}
        if method == "create_address":
            self.highest += 1
            self.created.append(self.highest)
            return {"address": "8" + "C" * 94, "address_index": self.highest}
        if method == "store":
            return {}
        raise AssertionError(method)


class WarmupTests(unittest.TestCase):
    def wallet(self):
        wallet = view_wallet.ViewWallet.__new__(view_wallet.ViewWallet)
        wallet.rpc = FakeRpcWallet()
        return wallet

    def test_warmup_advances_past_stored_minor(self):
        wallet = self.wallet()
        current, created = wallet.warm_up_to(5)
        self.assertEqual((current, created), (5, 5))
        self.assertEqual(wallet.rpc("create_address")["address_index"], 6)

    def test_warmup_noop_when_already_ahead(self):
        wallet = self.wallet()
        wallet.rpc.highest = 9
        self.assertEqual(wallet.warm_up_to(5), (9, 0))

    def test_stored_max_minors_sqlite(self):
        folder = Path(tempfile.mkdtemp())
        store = SqliteStore(folder / "book.sqlite3")
        self.assertEqual(view_wallet.stored_max_minors(store), {})
        with closing(store.connect()) as db, db:
            for i, minor in enumerate((1, 4, 2)):
                db.execute("INSERT INTO invoices VALUES (?,?,?,?,?,?,?,NULL,NULL)",
                           (f"id{i}", f"owner{i}", f"addr{i}", 0, minor, PRICE, 1))
        self.assertEqual(view_wallet.stored_max_minors(store), {0: 4})


class FakeWallet:
    """Wallet.allocate stand-in that hands out sequential minors starting at 1."""

    def __init__(self):
        self.next = 1

    def allocate(self):
        minor = self.next
        self.next += 1
        return "8" + f"{minor:02d}" + "B" * 92, 0, minor


def sqlite_path():
    folder = Path(tempfile.gettempdir()) / ("view-test-" + uuid.uuid4().hex)
    folder.mkdir()
    return folder / "book.sqlite3"


class CollisionGuardTests(EnvMixin, unittest.TestCase):
    def setUp(self):
        self.clear_env()

    def seed(self, store, minors):
        with closing(store.connect()) as db, db:
            for minor in minors:
                db.execute("INSERT INTO invoices VALUES (?,?,?,?,?,?,?,NULL,NULL)",
                           (f"old{minor}", f"oldowner{minor}", "8" + f"{minor:02d}" + "B" * 92, 0, minor, PRICE, 1))

    def new_invoice(self, app, client):
        client.get("/", base_url="http://127.0.0.1:8787")
        return client.post("/api/invoices", base_url="http://127.0.0.1:8787", json={},
                           headers={"Origin": "http://127.0.0.1:8787"})

    def test_local_view_wallet_skips_stored_subaddresses(self):
        os.environ["WALLET_RPC_LOCAL_VIEW"] = "1"
        store = SqliteStore(sqlite_path())
        self.seed(store, (1, 2, 3))
        app = create_app(store.database.parent, wallet=FakeWallet(), enabled=True, store=store)
        response = self.new_invoice(app, app.test_client())
        self.assertEqual(response.status_code, 200)
        with closing(store.connect()) as db:
            minor = db.execute("SELECT minor FROM invoices WHERE id = ?", (response.json["id"],)).fetchone()[0]
        self.assertEqual(minor, 4)

    def test_without_local_view_wallet_behaviour_unchanged(self):
        store = SqliteStore(sqlite_path())
        app = create_app(store.database.parent, wallet=FakeWallet(), enabled=True, store=store)
        response = self.new_invoice(app, app.test_client())
        self.assertEqual(response.status_code, 200)
        with closing(store.connect()) as db:
            minor = db.execute("SELECT minor FROM invoices WHERE id = ?", (response.json["id"],)).fetchone()[0]
        self.assertEqual(minor, 1)

    def test_turso_insert_ignore_collision_retries(self):
        os.environ["WALLET_RPC_LOCAL_VIEW"] = "1"
        rows = [dict(id="old1", owner="oldowner", address="8" + "01" + "B" * 92, account=0, minor=1,
                     amount=PRICE, created=1, paid=0, key_hash="")]

        class FakeTurso(TursoStore):
            def __init__(self):
                pass

            def query(self, sql, *args):
                if sql.startswith("SELECT id FROM invoices WHERE (account"):
                    account, minor, address = args
                    return [{"id": r["id"]} for r in rows if (r["account"] == account and r["minor"] == minor)
                            or r["address"] == address]
                raise AssertionError(sql)

            def secret(self):
                return b"s" * 32

            def by_owner(self, tx, owner):
                return self.row([r for r in rows if r["owner"] == owner])

            def insert(self, tx, row):
                clash = any(r["owner"] == row["owner"] or r["address"] == row["address"]
                            or (r["account"] == row["account"] and r["minor"] == row["minor"]) for r in rows)
                if not clash:
                    rows.append(dict(row, paid=0, key_hash=""))
                return self.by_owner(tx, row["owner"])

        store = FakeTurso()
        app = create_app(Path(tempfile.mkdtemp()), wallet=FakeWallet(), enabled=True, store=store)
        response = self.new_invoice(app, app.test_client())
        self.assertEqual(response.status_code, 200, response.json)
        self.assertEqual(rows[-1]["minor"], 2)
        self.assertEqual(len(rows), 2)


if __name__ == "__main__":
    unittest.main()
