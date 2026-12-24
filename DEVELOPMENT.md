# Development Handoff

## Book of Evil Telegram help

The public password notice after Chapter 7 retains the shared `#offline-nandi` link. The separate help panel works without the payment service. Leave `telegramPrivateUrl` empty in `index.html` until the author verifies a private Telegram destination. Set it to the full HTTPS t.me link for the author's private chat or a Telegram Business chat link. Check from a second account on a phone that it opens a private conversation with the intended recipient, never a public channel or comments. Enable phone notifications for that inbox and test both reader languages with checkout stopped. Telegram still needs internet access. Messages do not start the server or unlock content.

## Current Work

This workspace contains a Markdown manuscript and a standalone HTML reading page for *Private Communication and Digital Asset Security*.

- `private-communication-digital-asset-security.md` contains the manuscript, including Chapters 1-7 and a preview of Chapter 8.
- `index.html` presents the book as a responsive reader with a contents list, print styling, reading progress, and an English/Bangla language switch. The reader's prose, headings, lists, tables, glossary, and routine are localized. Commands, product names, URLs, addresses, and cryptographic examples remain in their original technical forms.
- `AGENTS.md` contains repository contribution guidance.

Chapter 6 documents an experimental BasicSwap 0.19.5 installation on Windows 10. It identifies the setup as version-specific, notes that native Windows use was discouraged by the project developers, and distinguishes reported results from unverified trading, synchronization, and long-term stability.

Chapter 7 documents a Litecoin wallet deposit and withdrawal experiment. It reports the return exchange deposit as detected and processing, and says that earlier wallet experiment did not test an LTC-to-XMR atomic swap. Sections 7.12 to 7.15 add later observations of bidding, posting an offer, and a complete LTC-to-XMR swap lifecycle, including the locks, the 10 Monero confirmations, and the automatic sweep, while noting that the costs and refund path were not recorded as completed results. Section 7.16 explains, in simple terms, how market makers can earn from atomic swaps and the limits and risks involved. The HTML reader has matching English and Bangla chapter content.

## Chapter 8 and payment demo

Open index.html directly with `start "" index.html` in Windows CMD. No build is required. Publish only the public files from Git. The ignored local _private directory holds the full Chapter 8 manuscript and both reader versions. Keep a separate private backup. Never serve the entire working directory, including _private, over HTTP.

The static and local readers share prices.js. The static reader uses access.css for themes and layouts, access.js for the dialogs and demo-api.js for the simulation. Change price in demo-api.js for new invoices. Local storage holds the mock invoice and session storage holds an example key for the current tab. Any correctly formatted example key can open the sample. These values convey no authorization.

1. Read Chapter 7, then open Chapter 8 and select Unlock Complete Book.
2. Select Try unlock simulation and simulate detection. Reload and resume the same invoice. Try each problem under Development and select Check again.
3. Simulate three confirmations, collect the example key, copy or download it and open the sample.
4. Reload to check session continuity. End the demo session. Try an invalid key, then paste or upload the example and unlock. Use a fresh browser profile to start another invoice.
5. Check English and Bangla navigation, dark mode, keyboard focus, Escape, print preview and widths of 320, 390, 768 and 1280 pixels. The payment dialog is in English.

## Local Python checkout

See README.md for setup and tests. The local server serves checkout.js in place of the static simulation. The old publishing bundle is a snapshot of the standalone demo only. Keep private data and credentials outside the deployed files.
