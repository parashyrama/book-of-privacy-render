# Anonymous Jobs

Chapter 9 pilot. All wallets, balances, referrals and transfers are simulated. No identity documents or real wallet details are needed. Use fictional data only.

## Windows preview

Install Node.js 20 or newer. No package installation is needed for the server. Double-click `start-jobs.bat` or run it from this directory. The browser opens at http://127.0.0.1:8749/ and the console stays open. Press Ctrl+C to stop. Alternatively run `node server.js` and open the address yourself.

Choose Cedar and apply to Finch's campaign. As Finch, hire Cedar. Submit work as Cedar. Return to Finch to approve and simulate payment. Each party can now leave one rating. Jobs are saved in the ignored .data directory. Local preview allows role switching, so never expose it to the internet.

## GitHub Pages

The root index.html is a standalone demo. Publish the repository root from main when ready. Each browser keeps its own board in local storage. This version does not share records with Render. Direct file preview also needs browser storage enabled.

## Render

Deploy this repository as a single Node web service using render.yaml. The shared version serves both UI and API on the Render URL. Open two separate browser profiles, post a test job in one and apply in the other. Use Refresh after each change. There are no seeded jobs in shared mode. Each new session gets a pseudonym and 1 simulated XMR. The session cookie lasts 30 days. Losing it loses access to that alias.

The default filesystem may reset on restart or redeploy. For persistence mount a disk and set DATA_DIR to its writable mount directory. Keep storage outside any published folder. The server writes a single JSON file including submissions and session tokens. Do not run multiple instances. Profiles, ratings and briefs are public to other participants. The server operator can read the stored data. This is a small test service without production moderation, rate limits, recovery, wallet login, proof of funds, settlement or referral verification.

## Tests

Run `node --test board.test.cjs server.test.cjs` from this folder. Optional browser smoke test with Playwright and Chrome installed: `node preview.test.cjs`. The browser test uses a temporary profile and fictional data.
