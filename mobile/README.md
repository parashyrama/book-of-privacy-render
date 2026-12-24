# Book of Privacy Monitor

Installable Android companion for [Book of Privacy](https://book-of-privacy-render.onrender.com). The app stays on the author's phone and sends notifications when:

1. A Monero payment arrives (`confirming` or `paid`)
2. The Render server goes down
3. The Windows `D:` drive / BasicSwapFresh ngrok wallet RPC tunnel disconnects

This is an Android APK only. It is not a web app.

## Install the APK

1. Copy `book-of-privacy-monitor.apk` to the phone (USB, Drive, or messaging).
2. On Android, open the file and allow **Install unknown apps** for the file manager or browser you used.
3. Install **Book of Privacy Monitor**.
4. Open the app and allow notifications when Android asks.

The APK is debug-signed so it can be installed directly. Play Store signing is not required.

## First launch

The dashboard checks immediately:

- **Render server** — `GET /healthz` (`Online` / `Down`)
- **D: drive / wallet tunnel** — `POST` to the ngrok `/json_rpc` URL  
  HTTP `401`, `405`, or `200` means **Connected**. `502`/`503`/`504`/`404`, timeout, or a connection error means **Disconnected**.

Tap **Start Background Monitor** and leave it running. Android shows a persistent low-priority status notification while the foreground service polls.

Default poll interval is 60 seconds. **Check Now** runs an immediate poll.

## Settings

Open **Settings** to change:

| Field | Default |
| --- | --- |
| Server URL | `https://book-of-privacy-render.onrender.com` |
| Direct Tunnel URL | `https://reoccupy-sequence-waking.ngrok-free.dev/json_rpc` |
| Monitor Token | empty |
| Poll Interval | `60` seconds (minimum 15) |

Values are stored in `SharedPreferences`.

## Payment notifications and the Monitor Token

Until `/api/monitor/status` is added to the Flask server, the app stays in health-check mode. Server and `D:` drive alerts still work.

After the backend patch in `backend/monitor_patch.md` is deployed:

1. Set `MONITOR_TOKEN` on Render, or derive it from `BOOK_SECRET`:

   ```bash
   python3 -c "import hashlib,hmac,os; print(hmac.new(os.environ['BOOK_SECRET'].encode(), b'monitor-status-v1', hashlib.sha256).hexdigest()[:40])"
   ```

2. Paste the same token into **Settings → Monitor Token**.
3. Tap **Check Now**. Paid / Confirming / Waiting counters and the recent invoice list should fill in.

The app then calls:

```http
GET <server_url>/api/monitor/status
X-Monitor-Token: <token>
```

If that endpoint returns 404, or no token is set, the app falls back to `/healthz` and the direct tunnel check.

## Notifications

- **New payment detected** — an invoice ID newly enters `confirming`
- **Payment confirmed** — an invoice ID newly enters `paid`
- **Server down** / **D: drive tunnel disconnected** — healthy → down
- **Back online** — down → healthy

Alerts are deduplicated in `SharedPreferences`, so the same invoice or outage is not repeated. The first successful payment poll records the current invoices as a baseline and does not notify for historical payments.

On Android 13+, grant **Notifications**. On Android 8+, the background monitor uses a foreground service. If the phone battery optimizer stops the service, exclude Book of Privacy Monitor from battery restrictions.

## Build from source

On Linux with OpenJDK 17+ and Android SDK 34. Prefer build-tools 35 if the JDK is 21 or newer:

```bash
export ANDROID_HOME="$HOME/android-sdk"
./mobile/build-apk.sh
```

The signed APK is written to `mobile/build/book-of-privacy-monitor.apk`.
