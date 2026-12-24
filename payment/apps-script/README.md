# Google Sheet storage for the hosted Book of Privacy checkout

Optional fallback. The chosen hosted storage is Turso (see RENDER-DEPLOY-GUIDE.md).
If `TURSO_DATABASE_URL` is not set and `APPS_SCRIPT_URL` is set, invoices and Book Key
records live in a Google Sheet instead of the local `book.sqlite3`. The Render server talks to this Apps Script web app.
Local `start-book.bat` keeps using SQLite and does not need any of this.

## Setup

1. Create a new Google Sheet, for example **Book of Privacy — invoices**.
2. In the Sheet: **Extensions > Apps Script**. Delete the default code and paste `Code.gs`. Save.
3. **Project Settings > Script Properties**: add `API_TOKEN` with a long random value
   (for example the output of `python -c "import secrets; print(secrets.token_urlsafe(32))"`).
   Keep it private. The same value goes into Render as `APPS_SCRIPT_TOKEN`.
4. Optional: run `setup` once from the editor to create the `Invoices` and `Settings` tabs.
   They are also created automatically on first use.
5. **Deploy > New deployment > Web app**: Execute as **Me**, Who has access **Anyone**.
   Authorize, then copy the web app URL ending in `/exec`. This is Render's `APPS_SCRIPT_URL`.
6. After editing `Code.gs`, use **Deploy > Manage deployments > Edit > New version** so the
   `/exec` URL serves the new code.

## Data

`Invoices` columns: `id, owner, address, account, minor, amount, created, paid, key_hash`.
`owner` is a random browser id, `key_hash` is the SHA-256 of the Book Key (never the key itself).
`Settings` stores a generated signing secret only if `BOOK_SECRET` is not set on Render.
Do not share the Sheet. Do not edit rows by hand unless you know what you are doing.

## Protocol

The server sends `POST` JSON `{"token": API_TOKEN, "action": ..., ...}`.
Actions: `secret`, `by_owner`, `create`, `owned`, `get`, `mark_paid`, `paid_by_key_hash`.
Every write runs under `LockService.getScriptLock()`. `GET` returns no data.
