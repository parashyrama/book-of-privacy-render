# Add `GET /api/monitor/status` to `payment/server.py`

This patch is read-only. It does not create invoices, claim keys, or return wallet addresses, owners, or Book Keys.

The Android monitor works immediately without this endpoint by checking `/healthz` and the ngrok wallet RPC tunnel. After this endpoint is live, the same app uses the Monitor Token for payment alerts.

## 1. Copy the blueprint

Copy `backend/monitor_blueprint.py` into the Book of Privacy repo as:

```text
payment/monitor_blueprint.py
```

`payment/requirements.txt` already includes Flask and requests.

## 2. Register the blueprint in `create_app`

In `payment/server.py`, inside `create_app(...)`, after `store` and `wallet` exist and before `return app`, add:

```python
    from monitor_blueprint import create_monitor_blueprint
    app.register_blueprint(create_monitor_blueprint(store=store, wallet=wallet))
```

A convenient place is immediately after the `/healthz` route:

```python
    @app.get("/healthz")
    def healthz():
        return jsonify(ok=True)

    from monitor_blueprint import create_monitor_blueprint
    app.register_blueprint(create_monitor_blueprint(store=store, wallet=wallet))
```

The existing `before_request` host check still applies. Android `GET` requests do not need an `Origin` header.

## 3. Configure the Monitor Token on Render

Set **one** of these environment variables on the `book-of-privacy` Render service:

| Variable | Purpose |
| --- | --- |
| `MONITOR_TOKEN` | Preferred. Any long random string. Paste the same value into the Android app Settings. |
| `BOOK_SECRET` | Already used by the book. If `MONITOR_TOKEN` is unset, the server accepts `HMAC-SHA256(BOOK_SECRET, "monitor-status-v1").hexdigest()[:40]`. |

Generate a token locally:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

If you prefer the derived token:

```bash
python3 -c "import hashlib,hmac,os; print(hmac.new(os.environ['BOOK_SECRET'].encode(), b'monitor-status-v1', hashlib.sha256).hexdigest()[:40])"
```

Keep `WALLET_RPC_URL` pointed at the current ngrok tunnel (`https://reoccupy-sequence-waking.ngrok-free.dev/json_rpc` unless the tunnel hostname changed). The monitor checks that URL with a 4 second budget. HTTP `200`, `401`, or `405` means the Windows `D:` drive / BasicSwapFresh wallet RPC is reachable.

Optional Cloudflare Access variables `CF_ACCESS_CLIENT_ID` and `CF_ACCESS_CLIENT_SECRET` are forwarded on the tunnel check when both are set. They are never returned in the JSON.

## 4. Storage notes

The blueprint lists invoices from:

- local `SqliteStore` (`book.sqlite3`)
- hosted `TursoStore`
- any store that implements `list_invoices(limit)`

The public JSON includes only:

```json
{
  "server_ok": true,
  "timestamp": 1798096000,
  "tunnel_ok": true,
  "tunnel_error": null,
  "summary": {
    "total_invoices": 3,
    "paid_count": 1,
    "confirming_count": 1,
    "waiting_count": 1
  },
  "recent_invoices": [
    {
      "id": "paidinvoice0001",
      "amount_xmr": 0.01,
      "stage": "paid",
      "confirmations": 10,
      "required_confirmations": 10,
      "paid": true,
      "created_at": 1700000000,
      "paid_at": 1700000400
    }
  ]
}
```

If hosted storage is a Google Sheet (`APPS_SCRIPT_URL`) and the sheet store has no `list_invoices` method, add one Apps Script action that returns invoice `id`, `amount`, `created`, `paid`, `account`, `minor`, and `address` to the server only. Do not add owner cookies or key hashes.

Unpaid invoice stages are filled from wallet transfers when the tunnel is up. If the tunnel is down, unpaid invoices stay `waiting` and `tunnel_ok` is `false`.

## 5. Verify after deploy

```bash
# Should be 401 without a token
curl -i https://book-of-privacy-render.onrender.com/api/monitor/status

# Should be 200 with the token
curl -i https://book-of-privacy-render.onrender.com/api/monitor/status \
  -H "X-Monitor-Token: $MONITOR_TOKEN"
```

Then open Book of Privacy Monitor, paste the same token into Settings, and tap **Check Now**. Payment counters and the recent invoice list should populate. Leave **Start Background Monitor** on so the phone can notify when an invoice enters `confirming` or `paid`.

## 6. Local tests for this blueprint

From this repository:

```bash
python3 -m pytest backend/test_monitor_blueprint.py
```
