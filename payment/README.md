# Privacy Payment System

A Windows-friendly Monero payment service with a standalone HTML checkout and a reusable JavaScript client. Each browser can resume its own invoice and claim a reusable key after payment. One database represents one product.

## Try the checkout

[Open the interactive demo](https://parashyrama.github.io/Privacy-Payment-System/) or open `index.html` locally. Create a test invoice, simulate payment, then save the demo key. Sign out and verify the key in the same tab. No wallet or XMR is needed.

The demo uses the checkout interface with simulated wallet and server responses. Run the local service below to verify actual payments. To publish the demo, enable GitHub Pages from the root of the `main` branch.

## Support development

Donate any amount of Monero (XMR) to help fund further development of Privacy Payment System. Scan the QR code or copy the mainnet address below. Donations do not create invoices or issue access keys.

<img src="donate.svg" width="246" alt="Monero donation address QR code">

```text
8B2qjWAanoGXoLjF8RQ1k57iEAEt1Je9qN5gnxT13AUL4ojqNY5dSzvTnbzzZWJWQCczGrU6PTHGofEpeXYDBsBs8LYDW2Z
```

## Run locally

Use Python 3.10 or newer. Double-click start-payment.bat. First launch creates a local Python environment and installs requirements.txt. Open http://127.0.0.1:8787/pay and stop with Ctrl+C. A fresh clone starts with invoice creation disabled.

To configure a new installation, create _private and copy settings.example.json to _private/settings.json. Replace the example address with a receiving subaddress owned by the intended wallet. Set basicswap to your local BasicSwap configuration path or omit it to use manual RPC setup. From CMD run:

```cmd
start-payment.bat setup
```

Setup checks the receiving address through loopback wallet RPC. Type ENABLE only when ready to create real invoices. BasicSwapFresh uses port 29998 and reads the login at startup. Manual setup stores RPC credentials in wallet.json. Keep all private settings, wallet files and SQLite backups outside Git. Never expose wallet RPC to the internet.

Invoices request 0.01 XMR, use a fresh subaddress and require ten confirmations and unlocked funds. Status checks run every twenty seconds while checkout is open. The QR encodes the address alone. Keep the original browser cookies until the key is saved. The original invoice owner can repeat a claim. Save the key before signing out.

## Integrate a client

The optional client setting is an absolute path to a trusted JSON manifest. The optional state setting points to an existing private directory containing wallet.json and book.sqlite3. Omit both for standalone operation. Back up that directory with the service stopped. Switching the product requires a separate database.

```json
{
  "page": "index.html",
  "assets": ["client.js", "styles.css"],
  "endpoint": "/api/product/content",
  "protected": {"en": "_private/content.html"}
}
```

The configured page is served at / and the payment page at /pay. Only explicitly listed public root files are served. The page may wrap demo markup in HTML comments named static-only and /static-only. An HTML comment starting with local: supplies replacement HTML. Load /payment.js before your client. See payment.html for the control IDs and paymentClient in payment.js for callbacks.

The server accepts requests at 127.0.0.1:8787. Use same-origin JSON POSTs. A browser page visit establishes the invoice owner cookie. Server authorization uses the cookie and paid database records. HTML and JavaScript filenames cannot authenticate a caller.

| API | Purpose |
| --- | --- |
| POST /api/invoices | Create or resume. Amounts are in atomic units. |
| GET /api/invoices/{id}/qr | Owner-only SVG address QR |
| GET /api/invoices/{id}/status | Check incoming transfers and confirmations |
| POST /api/access/claim | Submit id to receive a key and session |
| POST /api/access/verify | Submit key to establish a 24-hour session |
| GET /api/access/session | Check authorization |
| POST /api/access/recover | Original buyer's key recovery |
| POST /api/logout | Clear this browser session |

## Test

Run `start-payment.bat test` from CMD. The suite uses mock wallet responses and isolated databases. Live funds are unnecessary. Publishing this source repository does not deploy a remote service.
