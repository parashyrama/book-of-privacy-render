"""Unit tests for the read-only monitor blueprint."""
from __future__ import annotations

import hashlib
import hmac
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from flask import Flask

from monitor_blueprint import (
    create_monitor_blueprint,
    derived_monitor_token,
    expected_monitor_token,
    token_matches,
)


class FakeResponse:
    def __init__(self, status_code):
        self.status_code = status_code


class FakeSession:
    def __init__(self, status_code=401, error=None):
        self.status_code = status_code
        self.error = error
        self.trust_env = True
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def post(self, url, json=None, headers=None, allow_redirects=False, timeout=None):
        self.calls.append(
            {
                "url": url,
                "json": json,
                "headers": headers,
                "allow_redirects": allow_redirects,
                "timeout": timeout,
            }
        )
        if self.error:
            raise self.error
        return FakeResponse(self.status_code)


class SqliteStore:
    def __init__(self, database):
        self.database = Path(database)
        with closing(self.connect()) as db, db:
            db.execute(
                """
                CREATE TABLE invoices (
                  id TEXT PRIMARY KEY, owner TEXT, address TEXT, account INTEGER,
                  minor INTEGER, amount INTEGER, created INTEGER, paid INTEGER, key_hash TEXT
                )
                """
            )

    def connect(self):
        db = sqlite3.connect(self.database)
        db.row_factory = sqlite3.Row
        return db

    def insert(self, **row):
        with closing(self.connect()) as db, db:
            db.execute(
                "INSERT INTO invoices VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    row["id"],
                    row.get("owner", "owner-secret"),
                    row.get("address", "8" + "A" * 94),
                    row.get("account", 0),
                    row.get("minor", 1),
                    row.get("amount", 10_000_000_000),
                    row.get("created", 1_700_000_000),
                    row.get("paid"),
                    row.get("key_hash", "book-key-hash-secret"),
                ),
            )


class FakeWallet:
    def __init__(self, transfers_by_minor):
        self.transfers_by_minor = transfers_by_minor

    def transfers(self, row):
        return self.transfers_by_minor.get(row["minor"], {"in": [], "pool": []})


@pytest.fixture
def store(tmp_path):
    db = SqliteStore(tmp_path / "book.sqlite3")
    db.insert(id="paidinvoice0001", created=300, paid=400, minor=1)
    db.insert(id="confirminvoice02", created=200, paid=None, minor=2)
    db.insert(id="waitinginvoice03", created=100, paid=None, minor=3)
    return db


@pytest.fixture
def wallet():
    address = "8" + "A" * 94
    confirming_tx = {
        "txid": "a" * 64,
        "amount": 10_000_000_000,
        "confirmations": 3,
        "address": address,
        "subaddr_index": {"major": 0, "minor": 2},
        "locked": True,
    }
    return FakeWallet(
        {
            2: {"in": [confirming_tx], "pool": []},
            3: {"in": [], "pool": []},
        }
    )


def make_app(store, wallet, monkeypatch, status_code=401, error=None):
    session = FakeSession(status_code=status_code, error=error)
    monkeypatch.setattr("monitor_blueprint.requests.Session", lambda: session)
    monkeypatch.setenv("WALLET_RPC_URL", "https://wallet.example/json_rpc")
    app = Flask(__name__)
    app.register_blueprint(create_monitor_blueprint(store=store, wallet=wallet))
    app.session_stub = session
    return app


def auth_header(token):
    return {"X-Monitor-Token": token}


def test_derived_token_uses_book_secret(monkeypatch):
    monkeypatch.delenv("MONITOR_TOKEN", raising=False)
    monkeypatch.setenv("BOOK_SECRET", "super-secret-book")
    expected = hmac.new(b"super-secret-book", b"monitor-status-v1", hashlib.sha256).hexdigest()[:40]
    assert derived_monitor_token("super-secret-book") == expected
    assert expected_monitor_token() == expected
    assert token_matches(expected, expected)
    assert not token_matches("wrong-token-value-wrong-token-value-xx", expected)


def test_monitor_token_overrides_derived_secret(monkeypatch):
    monkeypatch.setenv("BOOK_SECRET", "super-secret-book")
    monkeypatch.setenv("MONITOR_TOKEN", "explicit-monitor-token")
    assert expected_monitor_token() == "explicit-monitor-token"


def test_status_requires_token(store, wallet, monkeypatch):
    monkeypatch.setenv("MONITOR_TOKEN", "explicit-monitor-token")
    app = make_app(store, wallet, monkeypatch)
    client = app.test_client()
    assert client.get("/api/monitor/status").status_code == 401
    assert client.get("/api/monitor/status", headers=auth_header("nope")).status_code == 401


def test_status_unconfigured_token_is_unavailable(store, wallet, monkeypatch):
    monkeypatch.delenv("MONITOR_TOKEN", raising=False)
    monkeypatch.delenv("BOOK_SECRET", raising=False)
    app = make_app(store, wallet, monkeypatch)
    response = app.test_client().get("/api/monitor/status", headers=auth_header("anything"))
    assert response.status_code == 503


def test_status_payload_hides_secrets_and_counts_stages(store, wallet, monkeypatch):
    monkeypatch.setenv("MONITOR_TOKEN", "explicit-monitor-token")
    app = make_app(store, wallet, monkeypatch, status_code=401)
    response = app.test_client().get(
        "/api/monitor/status", headers=auth_header("explicit-monitor-token")
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["server_ok"] is True
    assert payload["tunnel_ok"] is True
    assert payload["tunnel_error"] is None
    assert payload["summary"] == {
        "total_invoices": 3,
        "paid_count": 1,
        "confirming_count": 1,
        "waiting_count": 1,
    }
    blob = response.get_data(as_text=True)
    for secret in (
        "owner-secret",
        "book-key-hash-secret",
        "8" + "A" * 94,
        "BOOK-",
        "explicit-monitor-token",
        "WALLET_RPC",
    ):
        assert secret not in blob
    stages = {item["id"]: item["stage"] for item in payload["recent_invoices"]}
    assert stages["paidinvoice0001"] == "paid"
    assert stages["confirminvoice02"] == "confirming"
    assert stages["waitinginvoice03"] == "waiting"
    paid = next(item for item in payload["recent_invoices"] if item["id"] == "paidinvoice0001")
    assert paid["amount_xmr"] == 0.01
    assert paid["paid"] is True
    assert paid["paid_at"] == 400
    timeout = app.session_stub.calls[0]["timeout"]
    assert timeout[0] + timeout[1] <= 4
    assert app.session_stub.calls[0]["headers"]["ngrok-skip-browser-warning"] == "true"


@pytest.mark.parametrize("status_code", [200, 401, 405])
def test_tunnel_connected_statuses(store, wallet, monkeypatch, status_code):
    monkeypatch.setenv("MONITOR_TOKEN", "explicit-monitor-token")
    app = make_app(store, wallet, monkeypatch, status_code=status_code)
    payload = app.test_client().get(
        "/api/monitor/status", headers=auth_header("explicit-monitor-token")
    ).get_json()
    assert payload["tunnel_ok"] is True


@pytest.mark.parametrize("status_code", [404, 502, 503, 504])
def test_tunnel_down_statuses(store, wallet, monkeypatch, status_code):
    monkeypatch.setenv("MONITOR_TOKEN", "explicit-monitor-token")
    app = make_app(store, wallet, monkeypatch, status_code=status_code)
    payload = app.test_client().get(
        "/api/monitor/status", headers=auth_header("explicit-monitor-token")
    ).get_json()
    assert payload["tunnel_ok"] is False
    assert payload["tunnel_error"] == f"HTTP {status_code}"
    waiting = next(item for item in payload["recent_invoices"] if item["id"] == "confirminvoice02")
    assert waiting["stage"] == "waiting"


def test_tunnel_timeout(store, wallet, monkeypatch):
    import requests

    monkeypatch.setenv("MONITOR_TOKEN", "explicit-monitor-token")
    app = make_app(store, wallet, monkeypatch, error=requests.Timeout())
    payload = app.test_client().get(
        "/api/monitor/status", headers=auth_header("explicit-monitor-token")
    ).get_json()
    assert payload["tunnel_ok"] is False
    assert payload["tunnel_error"] == "timeout"
