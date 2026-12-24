"""Read-only Book of Privacy monitor endpoint.

Drop-in Flask blueprint for payment/server.py:

    from monitor_blueprint import create_monitor_blueprint
    app.register_blueprint(create_monitor_blueprint(store=store, wallet=wallet))

GET /api/monitor/status
Header: X-Monitor-Token: <token>

Token is MONITOR_TOKEN when set, otherwise
HMAC-SHA256(BOOK_SECRET, "monitor-status-v1").hexdigest()[:40].
"""
from __future__ import annotations

import hashlib
import hmac
import os
import time
from contextlib import closing
from typing import Any, Callable, Iterable

import requests
from flask import Blueprint, jsonify, request

ATOMIC_PER_XMR = 1_000_000_000_000
REQUIRED_CONFIRMATIONS = 10
RECENT_LIMIT = 25
TUNNEL_TIMEOUT = (2.0, 2.0)  # connect, read — total budget <= 4s
MONITOR_INFO = b"monitor-status-v1"
CONNECTED_STATUSES = {200, 401, 405}


def env_text(name: str) -> str:
    return os.environ.get(name, "").strip()


def derived_monitor_token(book_secret: str) -> str:
    digest = hmac.new(book_secret.encode("utf-8"), MONITOR_INFO, hashlib.sha256).hexdigest()
    return digest[:40]


def expected_monitor_token() -> str | None:
    configured = env_text("MONITOR_TOKEN")
    if configured:
        return configured
    book_secret = env_text("BOOK_SECRET")
    if book_secret:
        return derived_monitor_token(book_secret)
    return None


def token_matches(provided: str | None, expected: str | None) -> bool:
    if not provided or not expected:
        return False
    left = provided.encode("utf-8")
    right = expected.encode("utf-8")
    if len(left) != len(right):
        hmac.compare_digest(right, right)
        return False
    return hmac.compare_digest(left, right)


def cloudflare_access_headers() -> dict[str, str]:
    client_id = env_text("CF_ACCESS_CLIENT_ID")
    client_secret = env_text("CF_ACCESS_CLIENT_SECRET")
    if client_id and client_secret:
        return {
            "CF-Access-Client-Id": client_id,
            "CF-Access-Client-Secret": client_secret,
        }
    return {}


def check_wallet_tunnel(url: str | None = None, timeout: tuple[float, float] = TUNNEL_TIMEOUT) -> tuple[bool, str | None]:
    """Return (tunnel_ok, tunnel_error). 401/405/200 mean the RPC tunnel is reachable."""
    target = (url if url is not None else env_text("WALLET_RPC_URL")).strip()
    if not target:
        return False, "WALLET_RPC_URL is not set"
    headers = {"ngrok-skip-browser-warning": "true", "Content-Type": "application/json"}
    headers.update(cloudflare_access_headers())
    try:
        with requests.Session() as client:
            client.trust_env = False
            response = client.post(
                target,
                json={"jsonrpc": "2.0", "id": "monitor", "method": "get_version"},
                headers=headers,
                allow_redirects=False,
                timeout=timeout,
            )
    except requests.Timeout:
        return False, "timeout"
    except requests.RequestException:
        return False, "connection error"
    if response.status_code in CONNECTED_STATUSES:
        return True, None
    return False, f"HTTP {response.status_code}"


def _as_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _row_dict(row: Any) -> dict[str, Any] | None:
    if row is None:
        return None
    if isinstance(row, dict):
        data = dict(row)
    else:
        try:
            data = {key: row[key] for key in row.keys()}
        except Exception:
            return None
    invoice_id = data.get("id")
    if not isinstance(invoice_id, str) or not invoice_id:
        return None
    paid = data.get("paid")
    if paid in (0, "0", ""):
        paid = None
    return {
        "id": invoice_id,
        "address": data.get("address"),
        "account": _as_int(data.get("account")),
        "minor": _as_int(data.get("minor")),
        "amount": _as_int(data.get("amount")) or 0,
        "created": _as_int(data.get("created")),
        "paid": _as_int(paid) if paid not in (None, "") else None,
    }


def list_invoices(store: Any, limit: int = 200) -> list[dict[str, Any]]:
    """Load invoice rows from SqliteStore, TursoStore, or a store.list_invoices hook.

    Returned rows stay server-side. Public JSON never includes owner, address,
    account, minor, or key hashes.
    """
    if store is None:
        return []
    if hasattr(store, "list_invoices"):
        rows = store.list_invoices(limit)
        return [item for item in (_row_dict(row) for row in rows or []) if item]
    if hasattr(store, "database") and hasattr(store, "connect"):
        with closing(store.connect()) as db:
            fetched = db.execute(
                "SELECT id, address, account, minor, amount, created, paid "
                "FROM invoices ORDER BY created DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [item for item in (_row_dict(row) for row in fetched) if item]
    if hasattr(store, "query"):
        fetched = store.query(
            "SELECT id, address, account, minor, amount, created, paid "
            "FROM invoices ORDER BY created DESC LIMIT ?",
            limit,
        )
        normalized = []
        for row in fetched or []:
            if isinstance(row, dict) and row.get("paid") in (0, "0"):
                row = dict(row, paid=None)
            item = _row_dict(row)
            if item:
                normalized.append(item)
        return normalized
    return []


def amount_xmr(atomic: int) -> float:
    return round(atomic / ATOMIC_PER_XMR, 12)


def _progress_from_transfers(row: dict[str, Any], transfers: dict[str, Any]) -> dict[str, Any]:
    seen: set[str] = set()
    total = confirmed = 0
    count = 0
    for group in ("in", "pool"):
        for tx in transfers.get(group, []) or []:
            if not isinstance(tx, dict):
                continue
            txid = tx.get("txid", "")
            index = {"major": row.get("account"), "minor": row.get("minor")}
            if (
                not isinstance(txid, str)
                or len(txid) != 64
                or txid in seen
                or tx.get("double_spend_seen")
                or tx.get("subaddr_index") != index
                or tx.get("address") != row.get("address")
            ):
                continue
            amount = tx.get("amount")
            if type(amount) is not int or amount <= 0:
                continue
            seen.add(txid)
            total += amount
            if group == "in":
                depth = tx.get("confirmations", 0) or 0
                try:
                    depth = int(depth)
                except (TypeError, ValueError):
                    depth = 0
                if depth >= REQUIRED_CONFIRMATIONS and not tx.get("locked") and not tx.get("unlock_time"):
                    confirmed += amount
                count = max(count, min(depth, REQUIRED_CONFIRMATIONS))
    stage = "waiting"
    needed = row.get("amount") or 0
    if confirmed >= needed > 0:
        stage = "paid"
    elif total >= needed > 0:
        stage = "confirming" if count else "detected"
    elif total:
        stage = "insufficient"
    return {"stage": stage, "confirmations": count, "received": total, "confirmed": confirmed}


def _wallet_transfers(wallet: Any, row: dict[str, Any]) -> dict[str, Any] | None:
    if wallet is None or row.get("account") is None or row.get("minor") is None:
        return None
    try:
        if hasattr(wallet, "transfers"):
            return wallet.transfers(row)
        if hasattr(wallet, "call"):
            return wallet.call(
                "get_transfers",
                account_index=row["account"],
                subaddr_indices=[row["minor"]],
                pool=True,
                **{"in": True},
            )
    except Exception:
        return None
    return None


def classify_invoice(row: dict[str, Any], wallet: Any, tunnel_ok: bool) -> dict[str, Any]:
    paid_at = row.get("paid")
    confirmations = REQUIRED_CONFIRMATIONS if paid_at else 0
    stage = "paid" if paid_at else "waiting"
    if not paid_at and tunnel_ok:
        transfers = _wallet_transfers(wallet, row)
        if isinstance(transfers, dict):
            progress = _progress_from_transfers(row, transfers)
            stage = progress["stage"]
            confirmations = progress["confirmations"]
            if stage == "paid":
                # Payment is fully confirmed on-chain even if the buyer has not claimed yet.
                stage = "paid"
                confirmations = REQUIRED_CONFIRMATIONS
    public_stage = "confirming" if stage in {"detected", "insufficient"} else stage
    if public_stage == "confirmed":
        public_stage = "paid"
    return {
        "id": row["id"],
        "amount_xmr": amount_xmr(row.get("amount") or 0),
        "stage": public_stage,
        "confirmations": confirmations,
        "required_confirmations": REQUIRED_CONFIRMATIONS,
        "paid": bool(paid_at) or public_stage == "paid",
        "created_at": row.get("created"),
        "paid_at": paid_at,
    }


def summarize(invoices: Iterable[dict[str, Any]]) -> dict[str, int]:
    paid = confirming = waiting = 0
    total = 0
    for item in invoices:
        total += 1
        stage = item.get("stage")
        if item.get("paid") or stage == "paid":
            paid += 1
        elif stage == "confirming":
            confirming += 1
        else:
            waiting += 1
    return {
        "total_invoices": total,
        "paid_count": paid,
        "confirming_count": confirming,
        "waiting_count": waiting,
    }


def build_status_payload(
    store: Any = None,
    wallet: Any = None,
    list_fn: Callable[[Any], list[dict[str, Any]]] | None = None,
    tunnel_url: str | None = None,
) -> dict[str, Any]:
    tunnel_ok, tunnel_error = check_wallet_tunnel(tunnel_url)
    loader = list_fn or (lambda current: list_invoices(current))
    rows = loader(store) if store is not None or list_fn else []
    classified = [classify_invoice(row, wallet, tunnel_ok) for row in rows]
    classified.sort(key=lambda item: item.get("created_at") or 0, reverse=True)
    recent = classified[:RECENT_LIMIT]
    return {
        "server_ok": True,
        "timestamp": int(time.time()),
        "tunnel_ok": tunnel_ok,
        "tunnel_error": tunnel_error,
        "summary": summarize(classified),
        "recent_invoices": recent,
    }


def create_monitor_blueprint(
    store: Any = None,
    wallet: Any = None,
    list_fn: Callable[[Any], list[dict[str, Any]]] | None = None,
    tunnel_url: str | None = None,
) -> Blueprint:
    blueprint = Blueprint("monitor", __name__)

    @blueprint.get("/api/monitor/status")
    def monitor_status():
        expected = expected_monitor_token()
        provided = request.headers.get("X-Monitor-Token", "")
        if expected is None:
            return jsonify(error="Monitor token is not configured."), 503
        if not token_matches(provided, expected):
            return jsonify(error="Unauthorized."), 401
        payload = build_status_payload(
            store=store,
            wallet=wallet,
            list_fn=list_fn,
            tunnel_url=tunnel_url,
        )
        return jsonify(payload)

    return blueprint
