# Book of Privacy on Render — deployment guide

This folder is the combined deploy copy: the public reader files, `render.yaml`, and the
payment server in `payment/`. Nothing here has been pushed yet. Never put `_private/`,
wallet files, passwords, or tokens in this folder or in Git.

Hosted layout (free tier, no disk):

- **Render** free Python web service runs `payment/server.py --reader --no-browser`.
- **Turso** free database stores invoices and Book Key records (`TURSO_DATABASE_URL`, `TURSO_AUTH_TOKEN`).
  Google Sheets via Apps Script remains an optional fallback (`payment/apps-script/`).
- **Chapter 8** is served from `CHAPTER_8_EN_B64` / `CHAPTER_8_BN_B64` (gzip + base64).
- **Monero wallet RPC** (BasicSwapFresh, `127.0.0.1:29998` on your PC) is reached through a
  **Cloudflare Tunnel** protected by a **Cloudflare Access service token**.

Local `start-book.bat` is unchanged and still uses SQLite and the local wallet.

## 1. Turso database (free tier)

Install the Turso CLI (Windows: use WSL, or see https://docs.turso.tech/cli/installation), then:

```bash
turso auth login
turso db create book-of-privacy
turso db show book-of-privacy --url        # libsql://book-of-privacy-<org>.turso.io
turso db tokens create book-of-privacy     # the auth token; keep it private
```

- `TURSO_DATABASE_URL`: paste the `libsql://...` URL as shown. The server converts it to `https://` itself.
- `TURSO_AUTH_TOKEN`: the token from the last command.

The server creates the `invoices` and `settings` tables on startup. To revoke a leaked token:
`turso db tokens invalidate book-of-privacy`, then create a new one.

## 2. Chapter 8 values (gzip + base64)

Plain base64 of the English chapter is too large for an environment variable, so compress first.
Run in PowerShell on your PC:

```powershell
function Get-GzipBase64($path) {
  $bytes = [IO.File]::ReadAllBytes($path)
  $out = New-Object IO.MemoryStream
  $gz = New-Object IO.Compression.GZipStream($out, [IO.Compression.CompressionMode]::Compress)
  $gz.Write($bytes, 0, $bytes.Length); $gz.Close()
  [Convert]::ToBase64String($out.ToArray())
}
$priv = "C:\Users\user\Documents\Book of Parivacy\_private"
Get-GzipBase64 "$priv\chapter-8-en.html" | Set-Clipboard   # paste into CHAPTER_8_EN_B64
Get-GzipBase64 "$priv\chapter-8-bn.html" | Set-Clipboard   # paste into CHAPTER_8_BN_B64
```

Paste each value straight into Render's environment settings. Do not save them in this folder.

Also generate `BOOK_SECRET` once and keep it constant (changing it invalidates every Book Key):

```powershell
-join ((1..32) | ForEach-Object { '{0:x2}' -f (Get-Random -Max 256) })
```

## 3. Cloudflare Tunnel + Access service token for the wallet RPC

The wallet RPC must stay private. Cloudflare Access lets only Render, holding the service token, reach it.

1. Install `cloudflared` on the PC (not installed yet): https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
2. `cloudflared tunnel login`, then `cloudflared tunnel create book-wallet`.
3. Route a hostname, for example `monero-rpc.<yourdomain>`, to the tunnel:
   `cloudflared tunnel route dns book-wallet monero-rpc.<yourdomain>`.
   This needs a domain on your Cloudflare account.
4. Tunnel config (`%USERPROFILE%\.cloudflared\config.yml`):

   ```yaml
   tunnel: book-wallet
   credentials-file: C:\Users\user\.cloudflared\<tunnel-id>.json
   ingress:
     - hostname: monero-rpc.<yourdomain>
       service: http://127.0.0.1:29998
     - service: http_status:404
   ```

5. Run it: `cloudflared tunnel run book-wallet` (or install it as a Windows service).
   BasicSwapFresh must be running with its Monero wallet RPC on port 29998.
6. In **Cloudflare Zero Trust > Access > Service credentials > Service Tokens**, create a token.
   Save the **Client ID** and **Client Secret** (the secret is shown once).
7. In **Access > Applications**, add a **Self-hosted** application for `monero-rpc.<yourdomain>`
   with a policy **Action: Service Auth**, **Include: Service Token** = the token above.
   Without this policy the tunnel hostname would be public.
8. Render values:
   - `WALLET_RPC_URL` = `https://monero-rpc.<yourdomain>/json_rpc`
   - `WALLET_RPC_USER` / `WALLET_RPC_PASSWORD` = the BasicSwap Monero wallet RPC login
     (from BasicSwap's settings; never a seed or wallet password)
   - `CF_ACCESS_CLIENT_ID` / `CF_ACCESS_CLIENT_SECRET` = the service token
   - `WALLET_ADDRESS` = the primary address the invoices belong to (same as local `settings.json`)

The PC, BasicSwap, and the tunnel must stay online for new invoices and payment checks.
Existing paid Book Keys keep working while they are offline, because keys are checked against Turso.

Use a **view-only** wallet on the server side if possible: it can create subaddresses and see incoming
payments but cannot spend.

## 4. Private GitHub repo and Render Blueprint

1. Create a **private** GitHub repository, for example `parashyrama/book-of-privacy-render`.
2. From this folder:

   ```powershell
   cd "C:\Users\user\Documents\book-of-privacy-render-deploy"
   git init -b main
   git add .
   git status        # confirm no _private, .env, wallet.json, or *.sqlite3 files are listed
   git commit -m "Prepare Book of Privacy Render deployment"
   git remote add origin https://github.com/parashyrama/book-of-privacy-render.git
   git push -u origin main
   ```

3. In Render: **New > Blueprint**, connect the private repo, and fill in the `sync: false` variables:

   | Variable | Value |
   |---|---|
   | `PUBLIC_ORIGIN` | `https://book-of-privacy.onrender.com` (or leave empty to use Render's `RENDER_EXTERNAL_URL`) |
   | `TURSO_DATABASE_URL` | `libsql://...` from step 1 |
   | `TURSO_AUTH_TOKEN` | token from step 1 |
   | `BOOK_SECRET` | long random value from step 2 |
   | `CHAPTER_8_EN_B64` | gzip+base64 English Chapter 8 |
   | `CHAPTER_8_BN_B64` | gzip+base64 Bangla Chapter 8 |
   | `WALLET_RPC_URL` | `https://monero-rpc.<yourdomain>/json_rpc` |
   | `WALLET_RPC_USER` | wallet RPC username |
   | `WALLET_RPC_PASSWORD` | wallet RPC password |
   | `WALLET_ADDRESS` | primary Monero address |
   | `CF_ACCESS_CLIENT_ID` | Access service token Client ID |
   | `CF_ACCESS_CLIENT_SECRET` | Access service token Client Secret |

   `PYTHON_VERSION`, `CLIENT_MANIFEST`, and `ENABLE_INVOICES="false"` are set by `render.yaml`.
4. Deploy. Check `https://<service>.onrender.com/healthz` returns `{"ok": true}`, the reader loads,
   and Chapter 8 stays locked.
5. When the tunnel and wallet are confirmed working, set `ENABLE_INVOICES` to `true` and make one
   real 0.01 XMR purchase end to end.

Free Render services sleep after inactivity; the first visit after sleep takes longer to load.

## 5. Watching payments on Android (view-only wallet)

To see incoming invoice payments on your phone without exposing spending ability, restore a
**view-only** wallet in **Cake Wallet** or **Monerujo**:

- **Address**: the primary address, which starts with `4`.
- **Private view key**: from the wallet that owns the address.
- **Restore height** (or restore date): the wallet's creation height, or a little earlier.
- **Private spend key**: leave **blank**. That is what makes the wallet view-only.
- **Subaddress lookahead**: each invoice uses a new subaddress. Wallets scan a limited number of
  subaddresses (commonly 200 minor indexes in the first account). If more than about 200 invoices are
  ever created, later invoice subaddresses may not appear on the phone until the lookahead is raised.
  The server itself checks payments through the wallet RPC, so unlocking does not depend on the phone.

Never enter the private spend key or seed into the phone's view-only wallet, Render, or Git.
