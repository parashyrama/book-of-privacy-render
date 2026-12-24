# Book of Privacy

## Live Website (Render)

- **Book:** https://book-of-privacy-render.onrender.com/
- **Campaign page:** https://book-of-privacy-render.onrender.com/campaign.html

## Local reader for Windows

Use Python 3.10 or newer. Keep both chapter-8-en.html and chapter-8-bn.html in _private. In CMD from this directory run:

```cmd
start-book.bat
```

The launcher delegates to the independent Privacy Payment System repository, which installs its dependencies and opens http://127.0.0.1:8787/. Press Ctrl+C to stop. The local site disables new invoices until setup. Opening index.html directly or through GitHub Pages runs the separate simulation.

The payment repository has its own Git history. Its ignored _private/settings.json selects this folder’s payment-client.json and existing _private data directory. The manifest lists the reader files and protected endpoint. The payment service provides /payment.js and /pay. Use one launcher at a time. After exporting the repository beside the book, start-book.bat follows _private/payment-location.txt and tests run from the exported folder.

## Connect the wallet

With your own synchronized Monero mainnet wallet RPC running on loopback, run:

```cmd
start-book.bat setup
```

Press Enter to use BasicSwapFresh when offered. This verifies the book address and reads the RPC login from D:/BasicSwapt/BasicSwapFresh/basicswap.json at startup. Type ENABLE to activate invoices. Only the source name and activation flag are saved.

For manual setup choose n. Enter the RPC port (default 29998), RPC username and RPC password locally. These are HTTP Digest credentials. Never enter a wallet seed, spend key or wallet unlock password. Setup verifies that the open wallet owns the existing book subaddress. Type ENABLE to save the RPC login in _private\wallet.json and activate new invoices. The file contains plaintext credentials. Restrict access to your Windows account. A dedicated receiving wallet RPC is preferable where available. To pause invoices, set enable_invoices to false and restart. Outstanding invoices can still be checked.

The server creates and saves a fresh receiving subaddress in that same account per browser invoice. The QR encodes the address alone. The invoice amount is 0.01 XMR. The browser polls while checkout is open every 20 seconds. Keep the same browser profile and cookies, then reopen Unlock Complete Book to resume. A transfer to an earlier static QR has no invoice association. Preserve the invoice ID and transaction ID for manual investigation if cookies are lost.

After 1 confirmation (about 1–2 minutes), the server issues a reusable Book Key. Save it immediately. The reading session lasts 24 hours. Use Already Purchased to restore from the key. Keep private backups of _private/book.sqlite3 and both chapter files while the server is stopped. The database contains the signing secret and payment records. Never publish _private or serve the working folder directly.

## Tests

```cmd
cd "Privacy Payment System"
start-payment.bat test
```

Tests use isolated databases and a mock wallet. Check a real installation by confirming the address belongs to the expected account and checking the QR against the displayed address before accepting payments. A real receipt is still needed to validate the wallet integration.

## Deployment boundary

The server accepts requests only at 127.0.0.1:8787. The GitHub Pages site cannot reach this service on the seller's computer. For remote readers, deploy the reader and API together at a reachable HTTPS origin, set strict host and origin checks for that origin, enable secure cookies, add rate limits for invoice creation and polling, and keep wallet RPC on loopback. Never expose the RPC port. Only publish the public static assets if retaining the standalone demonstration.
