# Private Communication and Digital Asset Security

## A Practical Handbook for Students, Professionals, and Financial Clients

**Draft edition:** 1.0  
**Audience:** Beginners who want practical, lawful ways to improve communication privacy and protect digital assets.

## Contents

1. [Introduction](#introduction)
2. [Anonymity and Secure Pseudonymity](#anonymity-and-secure-pseudonymity)
3. [Public Visibility and Hidden Identity](#public-visibility-and-hidden-identity)
4. [Chapter 1: Tor Browser](#chapter-1-tor-browser-the-gateway-to-private-internet-access)
5. [Chapter 2: Onion Domains](#chapter-2-onion-domains-understanding-private-websites-and-services)
6. [Chapter 3: Monero and Private Cryptocurrency](#chapter-3-private-cryptocurrency-monero-and-confidential-digital-transactions)
7. [Chapter 4: Secure Private Communication](#chapter-4-public-chat-platforms-and-secure-private-communication)
8. [Chapter 5: PGP Encryption and Secure Authentication](#chapter-5-pgp-encryption-and-secure-authentication)
9. [Chapter 6: BasicSwap on Native Windows](#chapter-6-installing-basicswap-dex-natively-on-windows)
10. [Chapter 7: Using BasicSwap for Wallets and Atomic Swaps](#chapter-7-using-basicswap-for-wallets-and-atomic-swaps)
11. [Grab Your Password](#offline-nandi)
12. [Chapter 8: Apocalyptic AI](#chapter-8-apocalyptic-ai)
13. [A Personal Security Routine](#a-personal-security-routine)
14. [Glossary](#glossary)

## Introduction

Private communication and digital asset security are related, but they are not the same problem. Privacy concerns what information is collected and who can see it. Anonymity concerns whether an activity can be linked to a particular person. Encryption protects information from people who do not have the required keys. Financial security concerns whether assets remain under your control and reach the intended recipient.

No browser, messaging app, or cryptocurrency guarantees complete protection. Tools can reduce specific risks, while unsafe devices, misleading websites, compromised accounts, poor backups, or mistakes can undo those protections. The right first step is to identify what you need to protect and from whom.

This handbook introduces Tor Browser, onion services, Monero, and private messaging. It is educational material, not legal, financial, or tax advice. Laws and service availability differ by location. Follow applicable law and your organization’s policies. Never use a tool to conceal fraud, evade lawful obligations, or harm others.

### Start with a simple threat model

Write down the information you want to protect, the people or organizations you are concerned about, and the consequences if the information is exposed. A student may want to limit advertising trackers. A professional may need to protect a source or confidential client correspondence. A financial client may need to prevent account takeover and mistaken transfers. These situations need different safeguards.

Then consider your device and accounts. Keep your operating system and apps updated, use a password manager, turn on multifactor authentication where available, and protect devices with a strong passcode. Tools discussed here cannot compensate for a device that someone else can unlock or monitor.

## Anonymity and Secure Pseudonymity

Anonymity keeps others from knowing who you are. But if you offer to help someone today, how can they reach you tomorrow? Secure pseudonymity means using a consistent name that people can recognize while keeping it separate from your real identity.

Our community will use <a href="https://www.binance.com/register?ref=35023868" target="_blank" rel="noopener noreferrer">Binance</a> where legally available. Complete the required identity checks and choose a display name you haven’t used on personal accounts. In Binance Chat, find your Chat ID under Profile. Share it with members you want to hear from, or tap **+** to invite someone using their Chat ID.

**My Binance Chat name: GoddesKubera**

Try it yourself. You know me here as GoddesKubera. This book gives you a way to reach me without giving you my real name or phone number. If you find my profile on Binance, what can you tell about me? If you spot a clue that could link my pseudonym to my real identity, tell me privately in Binance Chat how you noticed it. Leave out personal details so we can discuss the risk without exposing anyone.

Binance knows your verified identity, and some transactions may reveal your legal name. Let trust grow as people keep their promises over time. A single payment proves little.

## Public Visibility and Hidden Identity

Imagine a writer who regularly publishes essays under a consistent pen name. Over time, readers recognize the writer’s voice, ideas and style. They share the essays, discuss them and look forward to new ones, without necessarily knowing the writer’s real name or private life.

### A public identity is not a personal identity

Anonymous publication need not establish a continuing public identity. Pseudonymity, on the other hand, allows work published under a consistent name to become recognizable without necessarily revealing who the author is in everyday life. Readers can judge the ideas and the quality of the work without needing the author’s private information.

A pen name alone, however, does not guarantee anonymity. Information an author makes public or links between accounts may reveal their identity.

### Consider the reader’s perspective

What can you learn from the published work? What remains unknown? Distinguish knowledge from assumptions and respect the author’s decision to keep personal information private.

**Thousands of people can recognize your work without knowing your real name.**

## Chapter 1: Tor Browser: The Gateway to Private Internet Access

### What Tor can and cannot do

Websites and network operators can collect information such as your IP address, browser characteristics, account identity, and activity. Trackers may connect visits across sites. Tor Browser routes web traffic through several volunteer-operated relays, making it harder for a destination website to identify your network address and harder for your local network to see which sites you visit.

Tor does not make a person invisible. Signing into a personal account can identify you to that service. Files opened in outside applications can make network connections outside Tor. A person monitoring both ends of a connection may be able to correlate traffic. Tor Browser also cannot protect information you choose to publish or a device that is already compromised.

### Install and begin safely

1. Visit the Tor Project’s official website by typing its address yourself or using a trusted bookmark. Check that the domain is exactly `torproject.org` and that the connection uses HTTPS.
2. Download Tor Browser for your operating system from the official download page. Avoid download mirrors, advertisements, and unsolicited links.
3. Install it using the instructions provided by the Tor Project. If the software offers a signature or checksum verification method and you know how to use it, verify the download before installation.
4. Open Tor Browser and connect. If your network blocks Tor, use the browser’s built-in connection assistance and follow current Tor Project guidance. Do not install unknown proxy extensions or configuration files.
5. Keep Tor Browser updated. Updates fix security issues and help the browser resist identification through unique configurations.

Exact screens can change between releases. Use current official instructions rather than a third-party walkthrough for installation details.

### Habits that protect privacy

- Use Tor Browser for the activity where you need it. Do not assume other browsers or apps automatically use Tor.
- Avoid signing into identifying accounts when your goal is to separate browsing from your identity.
- Do not install extra extensions, change advanced settings without a specific reason, or resize the browser in unusual ways. Distinctive configurations can make you easier to recognize.
- Treat downloaded documents cautiously. Office and PDF files may contact external services when opened. Where appropriate, view them offline or use Tor Browser’s built-in document viewer.
- Do not use torrents over Tor. They can expose your network address and consume relay capacity.
- Understand that HTTPS still matters. Tor protects the route to a site, while HTTPS protects the content of the connection between your browser and that site.

### Quick check

Before sensitive browsing, confirm that you opened Tor Browser from the official source, it is current, and you understand whether you will sign in. Keep your operating system updated and do not treat a Tor connection indicator as proof that every app on the device is protected.

## Chapter 2: Onion Domains: Understanding Private Websites and Services

### How onion addresses work

An onion service is a website or other service reachable through the Tor network. Its address ends in `.onion`. Onion connections are carried within Tor, and the address identifies the service cryptographically. A modern onion address is long and difficult to memorize, so even a small typo can take you somewhere else or lead nowhere.

Onion services can support private publishing, communication, and access to services for people facing network restrictions. The `.onion` ending does not certify that a service is legitimate, safe, or lawful. Anyone can operate an onion service, including scammers.

### Find and verify addresses

Obtain an onion address from the service’s official, independently trusted source. For a known organization, begin at its established website or verified account and follow its link to the onion service. Check the address carefully. Be cautious when an address comes only from a forum post, direct message, search result, or sponsored listing.

If the service publishes signed announcements or another verification method, use the instructions on its established official site. Do not enter passwords, recovery phrases, or payment information just to test a link. A familiar logo and professional design do not prove authenticity.

### Recognize common warning signs

Stop if a site pressures you to act immediately, requests a wallet recovery phrase, asks you to install an unknown program, or demands payment in an unusual form. Be skeptical of claims that a site is “official” solely because it uses Tor. Do not reuse a password on an unfamiliar site. If you think you reached a fake service, close the tab, avoid downloading anything, and reach the organization through a known contact method.

### Quick check

Use the exact address from a trusted source, check it before entering information, and evaluate the service itself. Tor can help protect a connection; it cannot vet the person operating the destination.

## Chapter 3: Private Cryptocurrency: Monero and Confidential Digital Transactions

### Privacy and public blockchains

Many blockchains publish transaction data for anyone to inspect. Addresses may not contain a person’s name, but transaction amounts, timing, and links between transactions can reveal patterns. Exchanges and other services may also collect identity and account information. A pseudonymous address is not the same as an anonymous person.

Monero is designed to obscure transaction details on its blockchain using protocol-level privacy mechanisms. That design does not make every user anonymous in every situation. Network observations, device compromise, exchange records, reused personal information, and voluntary disclosures can still connect activity to a person. Wallets and services also differ in their security and reliability.

### Protect a wallet and its recovery phrase

A wallet manages the keys that authorize spending. A recovery phrase can restore access to funds, so anyone who obtains it may be able to take the funds. Treat the phrase like the most sensitive key to a safe.

1. Obtain wallet software from the project’s official website or a well-established app store listing linked from that site. Verify the publisher and beware of search advertisements and lookalike names.
2. Create the wallet on a device you control and keep updated. Follow the wallet’s guidance for recording its recovery phrase.
3. Write the phrase on paper or another suitable offline medium and store it securely. Do not photograph it, email it, put it in cloud notes, or share it with support staff.
4. Consider whether a second secure backup is appropriate. Protect backups from theft, fire, water, and unauthorized access. A backup that is too easy to find can be as risky as no backup.
5. Test your recovery process with an empty or low-value wallet before relying on it. Never type a real recovery phrase into a website, chat, or unsolicited support form.

### Verify transfers and manage risk

Before sending a lawful transfer, confirm the recipient and address through a trusted channel. Malware can replace copied addresses, so compare the complete address in the wallet before approving. Check the network, amount, and fee. For a new recipient or a significant amount, consider a small test transfer and independently confirm receipt before sending more.

Blockchain transfers are generally difficult or impossible to reverse. Do not send funds because someone is threatening you, promising guaranteed returns, offering urgent technical support, or claiming they need your recovery phrase. Keep records needed for your personal accounting and legal obligations. Consider volatility, custody risk, fees, and local tax rules before holding or transferring cryptocurrency.

### Quick check

Pause before every transfer. Verify the recipient, address, amount, and network on the device you are using. Protect the recovery phrase offline, and remember that privacy features do not prevent scams or restore funds sent to the wrong address.

## Chapter 4: Public Chat Platforms and Secure Private Communication

### Public, private, and encrypted are different

Public channels are intended for broad visibility. Private groups restrict membership, but their administrators or platform may still have access to information. End-to-end encryption is designed so that only the communicating endpoints can read message contents. It does not automatically hide who communicated, when, or how often. Backups, linked devices, notifications, screenshots, and recipients can expose messages.

Signal and SimpleX Chat are examples of tools designed for private communication. Features and defaults change, so review each app’s current documentation and settings. Install apps using links from their official websites or the relevant official app store listing. Confirm you have selected the intended contact before sharing sensitive material.

### Verify people and devices

For high-risk conversations, verify the other person through a second trusted channel or use the app’s safety-number or identity-verification feature. A changed verification code can be routine after a reinstall or device change, but confirm it before continuing a sensitive conversation. Review linked devices and remove ones you no longer use. Set a strong device lock and protect notification previews if other people may see your screen.

### Communicate with care

- Share only what the recipient needs. Encryption cannot prevent a recipient from forwarding, photographing, or describing a message.
- Be cautious with group membership. Confirm participants and review membership when sensitive topics are discussed.
- Use disappearing messages only as a way to reduce retained copies, not as a guarantee that messages cannot be preserved.
- Keep apps updated and use their security settings intentionally. More restrictive settings can affect convenience or recovery, so understand the trade-off.
- If an account or device may be compromised, stop sharing sensitive information, contact the other person through a trusted channel, and follow the service’s recovery guidance.

### Quick check

Verify the contact, review who can see the conversation, check linked devices, and consider what would happen if the recipient saved the message. Use a secure channel, but also use sound judgment about the content you send.

## Chapter 5: PGP Encryption and Secure Authentication

### 5.1 Introduction to PGP

Privacy is not simply about hiding one's identity. It also means protecting information from unauthorized access, modification, interception, and impersonation. Pretty Good Privacy (PGP) is a family of cryptographic formats and practices used to encrypt information and create digital signatures. OpenPGP is the interoperable standard implemented by tools such as GnuPG.

When a message is encrypted to a recipient's public key, its contents are intended to remain unreadable to others without the matching private key. PGP can support confidential correspondence, protect sensitive files, and authenticate signed communications. It does not conceal all metadata or protect a compromised device.

### 5.2 Understanding public and private keys

Public-key cryptography uses a mathematically related key pair.

#### The public key

The public key can be shared. Others can use it to encrypt messages for its owner and to verify signatures made by the corresponding private key. A public key may include identifying user information, so review it before publishing.

#### The private key

The private key must remain under its owner's control. It is used to decrypt messages and create digital signatures. Never share it or upload it to an untrusted website. Export it only when creating a carefully protected backup or moving it to a device you control.

#### The passphrase

A passphrase protects the private key stored on a device. Use a long, unique passphrase and store it in a password manager if appropriate. A passphrase adds protection if a key file is copied, but it cannot protect a key while it is being used on a compromised device.

### 5.3 Choosing and installing PGP software

Several applications can manage OpenPGP keys. Examples include GnuPG with a suitable desktop interface, Gpg4win with Kleopatra on Windows, GPG Suite on macOS, and OpenKeychain on Android. Availability and maintenance status can change. Check each project's official site for current supported platforms and releases.

GPG4USB has been used as an educational graphical interface, but it is an older application. Do not rely on it for sensitive modern communications unless its current maintenance and security can be independently established. Prefer actively maintained software, download it from the official project, and verify its authenticity using the project's published instructions.

Official project resources:

- [GnuPG](https://gnupg.org/)
- [Gpg4win](https://www.gpg4win.org/)
- [GPG Suite](https://gpgtools.org/)
- [OpenKeychain](https://www.openkeychain.org/)
- [GPG4USB downloads](https://www.gpg4usb.org/download.html) and [documentation](https://www.gpg4usb.org/docu.html) (older project)

### 5.4 Generating a key pair

Use the key-generation workflow in your chosen OpenPGP application. The exact screens vary, but you will typically choose an identity label, a key type and size, an expiration date, and a passphrase. Follow the software's current defaults unless you understand why a different setting is needed. Create the keys locally on a device you control.

Names, email addresses, and comments attached to a key may be visible to anyone who receives it. Use only identity details you are comfortable sharing. Consider an expiration date and learn how to renew or replace the key before relying on it for long-term communication.

### 5.5 The public key format

Public keys are often shared as ASCII-armored text. A key block begins and ends with marker lines and contains encoded data. Example placeholders are not working keys:

```text
-----BEGIN PGP PUBLIC KEY BLOCK-----
[Illustrative public key data]
-----END PGP PUBLIC KEY BLOCK-----
```

When sharing a real public key, include the complete exported block. Use the application's export or copy function so the text is not truncated or altered. A checksum or integrity field, when present, helps detect accidental corruption. It does not prove that the key belongs to the person you expect.

### 5.6 The private key format

Private keys may also be exported as text, but the export contains secret material. Never post it, send it in ordinary chat, or paste it into a website. Protect any backup with strong encryption and store it somewhere access-controlled and separate from the device where possible. Confirm that a backup can be restored before depending on it.

```text
-----BEGIN PGP PRIVATE KEY BLOCK-----
[Confidential placeholder; never share a real private key]
-----END PGP PRIVATE KEY BLOCK-----
```

### 5.7 Fingerprints and identity verification

A fingerprint is a short representation of a public key's identity. Compare the full fingerprint with the key owner using a separate trusted channel, such as a direct in-person check or a previously verified phone number. Do not trust a key merely because a name or email address matches. A fingerprint confirms which key you have, but you must independently confirm who controls that key.

```text
A1B2 C3D4 E5F6 7890 1234 5678 90AB CDEF 1234 5678
```

This is an illustrative fingerprint only. It is not a password, private key, or authentication code.

### 5.8 How encrypted communication works

The sender obtains and verifies the recipient's public key, then encrypts the message for that key. The recipient uses the corresponding private key to decrypt it. The encrypted text can travel through an ordinary channel, but the channel may still reveal sender, recipient, time, and message size.

```text
-----BEGIN PGP MESSAGE-----
[Illustrative encrypted message data]
-----END PGP MESSAGE-----
```

An encrypted message is different from both a public key and a private key. Encryption does not prove who sent a message. For that, verify a digital signature and the signing key's fingerprint.

### 5.9 Decrypting a message

Open the complete encrypted message in compatible OpenPGP software. The application identifies a matching private key and may request its passphrase. Once decrypted, read the message in the application and avoid leaving sensitive plaintext in shared folders or unnecessary backups. The private key does not need to be exported to decrypt a message.

An error such as “No data” often means the input is empty, incomplete, or not a valid encrypted message. Copy the complete block, including its start and end markers, and confirm the sender used a compatible format. Never troubleshoot by pasting a private key or passphrase into a website.

### 5.10 Challenge-response authentication

In a challenge-response design, a service creates a random challenge and encrypts it to a registered public key. The user decrypts the challenge and returns the required response, demonstrating access to the corresponding private key. Use this only when the service provides a documented, legitimate workflow and the challenge's meaning is clear.

Treat unexpected challenges as suspicious. Attackers can use phishing pages to trick people into decrypting data or revealing authentication responses. Do not decrypt or return a challenge just because someone asks. Verify the request by navigating to the service through a known address and following its official instructions. Whether this counts as a separate authentication factor depends on the overall design. PGP alone does not guarantee secure multifactor authentication.

### 5.11 Digital signatures

A digital signature can help establish that content was signed by the holder of a particular private key and that the signed content has not changed. It does not prove that the signer is honest or that a signing key has not been stolen. Verify the signature and confirm the key's fingerprint through an independent trusted channel before relying on it.

### 5.12 Essential security practices

- Keep the private key and passphrase confidential. Never disclose either to support staff or a website.
- Use a long, unique passphrase and keep the operating system and encryption software updated.
- Make protected backups and verify that you can restore them.
- Verify fingerprints independently before trusting a public key.
- Prefer maintained software and follow its official installation and update guidance.
- Minimize unnecessary copies of decrypted messages.
- If a key is lost or compromised, publish a revocation using the software's documented process, notify contacts through a trusted channel, and create a replacement key.
- Remember that encryption does not make an untrustworthy website safe or hide all communication metadata.

### 5.13 Conclusion

PGP can encrypt messages and files, support digital signatures, and provide proof that a person controls a particular key. Its benefits depend on sound key management, verified identities, maintained software, and secure devices.

**Share your public key. Protect your private key. Verify identities before trusting communications.**

## Chapter 6: Installing BasicSwap DEX Natively on Windows

### 6.1 Introduction

BasicSwap is an open-source decentralized exchange designed to support peer-to-peer cryptocurrency swaps. It uses Particl's decentralized messaging infrastructure to distribute offers and coordinate communication. Atomic swaps are intended to exchange assets without a centralized exchange taking custody, but they still involve software, network, counterparty, and market risks.

This chapter records one native Windows 10 installation experiment. BasicSwap's developers have discouraged native Windows operation. The commands and compatibility notes below are version-specific, may become stale, and should be checked against current official documentation before use. This is not a recommendation to install or trade with real funds.

### 6.2 Required technologies and tested environment

The experiment used Python, Git, pip, Microsoft C++ Build Tools, GnuPG, Monero software, Particl Core, and Chrome. GnuPG is relevant to verifying downloaded software. A remote Monero node was used to avoid storing the full Monero blockchain locally.

Tested environment reported by the experiment:

- Windows 10
- Python 3.14.2
- Git 2.45.1
- BasicSwap 0.19.5
- Cmder terminal
- F: drive for application and wallet storage

Compatibility with other versions is not established by this report. Confirm supported versions from the [BasicSwap documentation](https://basicswapdex.com/) and [official source repository](https://github.com/basicswap/basicswap) before proceeding.

### 6.3 Downloading the source

The experiment cloned the official repository to `F:\basicswap` using Cmder:

```bat
F:
cd \
git clone https://github.com/basicswap/basicswap.git
cd basicswap
```

Review the repository instructions and release tags. For reproducible setup, use a reviewed release rather than assuming the latest branch is compatible with the recorded steps.

### 6.4 Creating a Python environment

From the source directory, create and activate a virtual environment, then install the package:

```bat
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install .
```

The test used Python 3.14.2, but a successful installation on one setup does not establish compatibility with every dependency or later release.

### 6.5 Installing C++ Build Tools

Some dependencies may compile native code. The experiment installed Microsoft Visual Studio 2022 Build Tools with the C++ workload:

```bat
winget install --id Microsoft.VisualStudio.2022.BuildTools --exact --override "--wait --passive --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended --installPath F:\VSBuildTools"
call "F:\VSBuildTools\VC\Auxiliary\Build\vcvars64.bat"
python -m pip install -r requirements.txt
basicswap-prepare --help
```

The help output only confirms that the preparation command can start. It does not verify wallet setup, network synchronization, or successful swaps.

### 6.6 Architecture at a glance

- **Browser:** Displays the local graphical interface.
- **BasicSwap:** Python application and swap coordinator.
- **Monero:** Provides Monero wallet and transaction functionality.
- **Particl:** Provides decentralized messaging and peer-to-peer communication.
- **Remote node:** Supplies Monero blockchain information in this experiment.
- **Peer-to-peer network:** Distributes offers and supports trading communication.

BasicSwap coordinates these components. Each external node and peer introduces availability, privacy, and trust considerations.

### 6.7 Preparing wallets

The experiment initialized Monero and Particl while excluding Bitcoin, using a separate data directory:

```bat
basicswap-prepare --datadir=F:\BasicSwapData --withcoin=monero,particl --withoutcoin=bitcoin
```

The preparation utility may download cryptocurrency software, verify signatures, extract executables, and initialize wallets. Read current prompts and official documentation before approving downloads or setup actions. Never paste a recovery phrase into a website, chat, or support request. Store it offline and securely. Anyone who obtains it may gain access to the associated wallet. If it is exposed, treat the wallet as compromised and follow the wallet project's recovery guidance before funding a replacement.

### 6.8 Configuring a remote Monero node

A full Monero blockchain can require substantial storage. A remote node avoids keeping the full chain locally, but the node operator may observe connection metadata and queried wallet data. Public nodes can be unreliable, change policy, or disappear. Prefer a node you operate or otherwise trust when your threat model requires it.

The experiment edited `F:\BasicSwapData\basicswap.json` and used settings similar to these in the Monero configuration section:

```json
{
  "manage_daemon": false,
  "manage_wallet_daemon": true,
  "rpcport": 18089,
  "rpchost": "node3.monerodevs.org",
  "trusted_daemon": false
}
```

The specific public endpoint is an experiment detail, not a current recommendation. Verify the endpoint through trusted, current sources before use. An open TCP port does not prove that an RPC endpoint is genuine, synchronized, or safe. Do not expose wallet RPC ports to the public internet. The experiment checked connectivity with:

```powershell
Test-NetConnection node3.monerodevs.org -Port 18089
curl.exe http://node3.monerodevs.org:18089/get_info
```

Use current project guidance for endpoint verification and connection security. Avoid sending sensitive wallet information to an untrusted node.

### 6.9 Windows signal compatibility note

The experiment encountered `AttributeError: module 'signal' has no attribute 'SIGHUP'` in a BasicSwap Python module. `SIGHUP` is not available in native Windows Python. A local workaround guarded signal registration with an availability check:

```python
if hasattr(signal, "SIGHUP"):
    signal.signal(signal.SIGHUP, signal_handler)
```

The affected path in that installation was `F:\basicswap\.venv\Lib\site-packages\basicswap\bin\run.py`. Editing files under `site-packages` is a local patch, not a supported upstream fix. It may be overwritten on reinstall or upgrade, and other Windows incompatibilities may remain. Keep a record of the change and review upstream fixes before applying it to another version.

### 6.10 Starting the local interface

The experiment launched BasicSwap with:

```bat
basicswap-run --datadir=F:\BasicSwapData
```

With the process running, the local interface was opened at [http://127.0.0.1:12700](http://127.0.0.1:12700). This address is loopback-only on the local machine. Do not change the bind address or expose the interface to a network unless you understand and have secured the consequences.

The interface included an order book, Smart Buy, wallet views, offer creation and management, bid requests, swap status, and settings. Labels and features may differ across releases.

### 6.11 Reported results and unverified items

The experiment reported a native Windows launch, dependency compilation, Monero and Particl wallet initialization, remote Monero RPC connectivity, a local SIGHUP compatibility patch, and a browser-based interface. It also reported that full network synchronization was not verified.

The following remained unverified:

- USDT-to-XMR trading support
- A successful atomic swap
- Long-term Windows stability
- Complete network synchronization

Do not interpret an interface launch, wallet initialization, or RPC response as proof that trading is safe or functional. Do not deposit funds until software authenticity, current network status, wallet recovery, and the intended trade have been independently checked. Start only with an amount you can afford to lose and comply with applicable laws and regulations.

### 6.12 Conclusion

This experiment documented a reported BasicSwap 0.19.5 installation on Windows 10 without Linux, WSL, or Docker, using Python, Git, and Microsoft C++ Build Tools. Native Windows operation was discouraged by the developers, the signal workaround was local, and real trading functionality was not verified. Treat this as a historical setup report and consult current official documentation before making changes to a system or wallet.

## Chapter 7: Using BasicSwap for Wallets and Atomic Swaps

### 7.1 Introduction

BasicSwap DEX is designed to let users exchange supported cryptocurrencies directly through atomic swaps, without depositing assets into a centralized exchange. It runs on the user's computer and provides a local interface for wallets, offers, and peer-to-peer transactions. Users should still verify wallet security, software authenticity, trade terms, and counterparty risk. Decentralization does not guarantee anonymity or prevent loss.

This chapter records a practical Litecoin wallet experiment. Its amounts, offers, fees, and interface labels are historical observations from that experiment, not current prices or recommendations. Chapter 6 documents the Windows installation context. That wallet experiment did not include a complete LTC-to-XMR atomic swap. Sections 7.12 to 7.15 record later observations of bidding, posting an offer, and the lock and confirmation stages of such a swap.

### 7.2 Accessing BasicSwap

With BasicSwap running, open a browser at `http://127.0.0.1:12700`. This loopback address points to an application on the same computer. The interface in the experiment showed an order book, Smart Buy, wallets, offer creation and management, bid requests, active swaps, and network settings. Features can differ by release.

### 7.3 Understanding the communication network

BasicSwap uses messaging networks to distribute offers and coordinate exchanges. Nostr was available as a network option in the experiment. To enable it, the experiment opened Settings, selected Networks, chose **Add Nostr**, applied the change, restarted BasicSwap, and checked that the network showed **Active**.

A received-message counter indicates network messages, not necessarily the number of available offers. Direct connections to Nostr relays may expose a user's IP address to relay operators. BasicSwap's Tor option may reduce some network-level exposure, but does not guarantee anonymity. Verify current network options and privacy behavior in the official documentation.

### 7.4 Understanding wallet synchronization

The experiment used these wallet configurations:

| Cryptocurrency | Configuration used |
| --- | --- |
| Litecoin (LTC) | Light wallet using Electrum |
| Monero (XMR) | Full node |
| Particl (PART) | Full node |

A light wallet relies on an external server and avoids downloading the full blockchain. This introduces server availability and privacy trade-offs. A full node downloads and verifies blockchain data, requiring more storage and synchronization time. Check that the relevant wallet is synchronized before starting a transaction. The experiment reported Monero synchronization but did not verify complete network synchronization overall.

### 7.5 Testing a cryptocurrency deposit

Before transferring a substantial amount, a small test transaction can confirm that a receiving wallet accepts funds. In the experiment, 20 USDT was converted to Litecoin on Binance, producing approximately 0.56464687 LTC. A 0.002 LTC withdrawal, with a 0.0001 LTC fee, sent 0.0019 LTC to the local BasicSwap wallet. The incoming funds appeared as pending before confirmation and then became available.

The deposit procedure was:

1. Open the Litecoin wallet in BasicSwap and locate its deposit section.
2. Copy the displayed Litecoin address.
3. In the sending wallet, select Litecoin and the native LTC network.
4. Verify the full destination address against the BasicSwap screen.
5. Enter a small test amount and review the fee and network.
6. Confirm the transfer and wait for blockchain confirmation.
7. Check the receiving wallet's status before sending any additional funds.

Always verify the asset and network on both sides. A small test reduces some address and network mistakes, but cannot guarantee future transfers or service crediting.

### 7.6 Testing a withdrawal from BasicSwap

Receiving funds does not prove that a wallet can send them. The experiment tested a return withdrawal to a Binance Litecoin deposit address and enabled **Subtract Fee**. The BasicSwap wallet showed 0.00190000 LTC before withdrawal. The recorded fee was 0.00000250 LTC, and Binance detected a 0.00189750 LTC deposit for processing.

The outgoing transaction produced a transaction ID (TxID), which can be used to inspect a transaction on the relevant blockchain. The experiment's record says the Binance deposit was detected and processing. It does not establish that the exchange completed final crediting.

### 7.7 Understanding transaction fees

Recorded amounts from this particular experiment:

| Description | Amount |
| --- | ---: |
| Initial test amount | 0.00200000 LTC |
| Binance withdrawal fee | 0.00010000 LTC |
| Received by BasicSwap | 0.00190000 LTC |
| BasicSwap withdrawal fee | 0.00000250 LTC |
| Return deposit detected by Binance | 0.00189750 LTC |
| **Recorded transaction fees** | **0.00010250 LTC** |

Fees vary with network conditions, transaction size, and service policies. This historical comparison does not predict current costs and excludes any costs not listed in the experiment.

### 7.8 Understanding blockchain confirmations

A transaction is created and broadcast, may appear as pending, and can later be included in a block. Each additional block adds a confirmation. A receiving service credits a deposit according to its own confirmation and risk requirements. Litecoin blocks are produced about every 2.5 minutes on average, but actual times vary. A pending wallet entry or a TxID is not the same as final credit by a receiving service.

### 7.9 Understanding the decentralized order book

Four offers appeared during the experiment:

| You send | You receive |
| ---: | ---: |
| 55.6097 LTC | 6 XMR |
| 27.8049 LTC | 3 XMR |
| 13.9024 LTC | 1.5 XMR |
| 0.5612 XMR | 5 LTC |

This small sample illustrates that a decentralized order book may have limited liquidity. Offers can set minimum amounts. The third offer required at least 0.75 XMR, above the experiment's available budget. Offer listings can become stale, disappear, or have terms that no longer fit a user's needs. Recheck the complete terms before accepting.

### 7.10 Creating a custom trading offer

When existing offers do not fit, BasicSwap allows a user to create an offer. In the experiment, the flow used **Create Single Offer** and had Trade, Terms, and Review stages. Review the currency pair, amounts, exchange rate, expiry, and all conditions before publishing. Publishing does not guarantee a counterparty will accept.

An educational LTC-to-XMR example used the historical rate displayed at the time:

- You send: LTC
- You receive: 0.055886900818 XMR per LTC (shown rate)
- Swap and network fees: excluded

This is a historical example, not a live rate, quote, or financial recommendation. Check units carefully and account for fees before deciding whether an offer is acceptable.

### 7.11 Understanding atomic swaps

An atomic swap uses cryptographic protocols and blockchain conditions to exchange assets across supported networks without a centralized custodian. The protocol is designed so that an exchange completes under agreed conditions or participants can use recovery paths after specified time locks. Swaps are not necessarily instant. Confirmations, network delays, software behavior, and time-locks affect completion. Understand recovery steps before committing funds.

### 7.12 The bidding scenario: taking an existing offer

There are two ways to arrange a Litecoin-to-Monero swap in BasicSwap. You can bid on an offer that someone else has published, or you can publish your own offer and wait for someone to bid on it. This section describes the first way.

To receive Monero as the taker, look for an offer in which the maker offers XMR and asks for LTC. A bid on that offer proposes to send Litecoin and receive Monero. Before bidding, check the rate, the minimum and maximum amounts, and whether the offer is still current.

Large offers can accept small partial bids. An offer with a maximum of about 50 XMR may still accept a bid of about 0.01 XMR, if its minimum amount allows it. On the bid confirmation screen, entering `-1` as the receiving address selects a fresh address, shown as **New Address**, instead of reusing an earlier one.

A bid can stay at **Request sent** until it expires. A smaller offer may belong to a person who is away from the computer and cannot accept the bid promptly. An offer may also be withdrawn while an automated maker replaces it with a fresh listing. A bid that is sent is not a completed swap. Check the bid status before assuming that a trade has started.

### 7.13 The offering scenario: posting your own offer

If bids on existing offers remain unanswered, you can reverse the roles by publishing your own offer. Open **Create Single Offer**, choose to send LTC and receive XMR, set the amounts and rate, and review the terms before publishing. Other participants, including automated trading bots, can then bid on your offer.

Three settings mattered in practice:

- **Rate.** A slightly competitive rate makes an offer more likely to attract a bid, but no rate guarantees that a counterparty will respond.
- **Auto-accept.** With auto-accept enabled through an automation strategy, BasicSwap accepts a qualifying incoming bid and starts the swap without a manual acceptance.
- **Lock window.** A generous lock window, such as 24 hours, leaves more time for recovery if the computer goes offline during the swap.

Once an incoming bid is auto-accepted and your Litecoin is committed to that swap, any further incoming bids on the same offer fail auto-accept, because the available balance is already in use. In the observed session, later bids were rejected with the message **Over remaining offer value** and were marked **Auto accept failed**. This is expected while a swap is in progress and does not mean the accepted swap has failed.

### 7.14 Real-world swap timing and lifecycle

An LTC-to-XMR atomic swap is not instant. Both blockchains must confirm their lock transactions, so expect roughly 30 to 60 minutes from acceptance until the Monero is available. Actual times vary with block intervals, network conditions, and required confirmations.

In an observed swap of 0.145 LTC for 0.0155 XMR, in which the local BasicSwap instance was the offer maker, the stages were:

1. An incoming bid was auto-accepted, and the two sides exchanged the script-lock messages.
2. The Litecoin lock transaction was published and confirmed. BasicSwap showed **Script coin locked**.
3. The counterparty published the Monero lock transaction, which was then confirmed. BasicSwap showed **Scriptless coin locked**.
4. The counterparty claimed the Litecoin on-chain. This claim revealed the cryptographic secret needed to spend the Monero lock. BasicSwap showed **Script coin lock released** and then **Script tx redeemed**.
5. BasicSwap waited for 10 Monero confirmations, about 20 minutes on its own, before it could spend the Monero lock. After those confirmations, it broadcasts the sweep transaction that moves the Monero into the local BasicSwap Monero wallet.

Once a bid is accepted, BasicSwap handles these stages automatically. No manual button click or command is needed to claim the Monero, as long as BasicSwap keeps running and its wallets stay connected. In the observed swap, the sweep happened automatically after the 10 Monero confirmations. About 0.01547 XMR then appeared in the local BasicSwap Monero wallet as pending, while it received its own confirmations. No button was pressed and no command was run to claim it.

### 7.15 Operational safety, sleep, disconnects, and recovery

During an active swap, keep the computer awake, keep BasicSwap running, and keep any external or USB drive that stores the BasicSwap data plugged in.

If the computer sleeps or the data drive disconnects, BasicSwap pauses and cannot advance the swap while it is offline. The funds are not immediately lost. When the computer is awake, the drive is reconnected, and BasicSwap is started again, it reads the saved swap state from its database and resumes automatically.

Do not unplug a USB data drive abruptly while BasicSwap is running. Interrupting a database write can corrupt the local state.

The lock timeout is a recovery path. With a 24-hour lock window, if the counterparty never completes the swap before the timeout expires, BasicSwap can broadcast the Litecoin refund transaction once it is online again, returning the Litecoin minus minor network fees. A brief interruption is usually recoverable. The serious risk is staying offline past the full lock timeout window. Check the swap status after any interruption instead of assuming that a refund has already happened.

### 7.16 Can atomic swaps be a business?

Some people use BasicSwap to earn money by acting as a market maker. A market maker offers to trade with anyone, and earns a small difference between the price at which it buys and the price at which it sells. This difference is called the spread.

In practice, a market maker:

- runs BasicSwap all day and night on a computer that stays on and online;
- posts offers with a spread, often about 1 to 5 percent;
- turns on auto-accept, so swaps start without someone waiting at the keyboard;
- serves buyers who are willing to wait 30 to 60 minutes, and to pay a spread, for a private swap that does not hand their coins to a centralized exchange. This is especially common for Monero.

There are real limits and risks:

- **Less trading volume.** Fewer people trade on BasicSwap than on large centralized exchanges. A very large amount of money can sit unused.
- **Locked funds.** During the 30 to 60 minutes of confirmations, the coins in a swap are locked and cannot be used for another trade.
- **Price changes.** Coin prices can move while funds are locked or waiting. If the market maker does not hedge or rebalance, meaning adjust holdings to reduce price risk, these price swings can be larger than the spread earned.
- **Laws and rules.** Local laws and compliance rules apply to running this kind of business. Check them before starting.

A regular merchant is different. A merchant accepts Monero directly from customers at checkout. The merchant only uses atomic swaps behind the scenes if they later want to change one coin into another privately.

### 7.17 Common errors and troubleshooting

#### Prevented double submit for form wallet

This message may appear after refreshing a wallet page following a withdrawal submission. It is intended to prevent duplicate form submission. Reopen the wallet page directly and check transaction history before taking any further action. Do not submit the withdrawal again until you know whether the first request was accepted.

#### Updating — Please wait

This can mean BasicSwap is refreshing wallet information. It does not by itself prove that initial blockchain synchronization is still running.

#### Incorrect transaction date — January 1, 1970

An unconfirmed transaction may temporarily show this date if a valid blockchain timestamp is not available or has not been processed correctly. Check transaction status and confirmation data before drawing conclusions.

#### SSL certificate verification failure

An external price-data request may fail certificate verification. This can affect displayed market prices without necessarily preventing blockchain transactions. Do not disable certificate verification as a workaround. Check the application update and certificate configuration through official support resources.

### 7.18 Privacy and security considerations

BasicSwap can reduce reliance on centralized exchanges, but it does not guarantee anonymity. Litecoin transactions are publicly visible. Centralized exchanges keep records, and external wallet servers and messaging relays may observe network metadata. Securely back up wallet keys and recovery phrases, and never share them. Follow applicable cryptocurrency laws and regulations.

### 7.19 Practical experiment results

The experiment reported that the BasicSwap local server ran, Nostr messaging was active, offers were discovered, the Litecoin wallet synchronized, a Litecoin deposit was confirmed in BasicSwap, and a Litecoin withdrawal was broadcast. Binance detected the return deposit and showed it as processing. The experiment also reported Monero blockchain synchronization, while complete network synchronization was not verified.

In that earlier wallet experiment, an LTC-to-XMR atomic swap was **not tested**. Later observations, recorded in sections 7.12 to 7.15, followed unanswered bids on existing offers, an LTC-to-XMR offer that was auto-accepted, and the full lifecycle of that swap: the locks, the claim, the 10 Monero confirmations, and the automatic sweep of about 0.01547 XMR into the local wallet. The swap costs and the refund path after a lock timeout were not recorded as completed results.

### 7.20 Conclusion

The experiment demonstrated that the local BasicSwap wallet received, held, and sent Litecoin, and that an activated messaging network discovered offers. The return deposit had only been detected and was still processing in the recorded result. Later observations added practical experience of both routes to a Litecoin-to-Monero swap: bidding on existing offers, and posting an offer that automated counterparties bid on. They also showed a complete Litecoin-to-Monero atomic swap from start to finish: bidding, offering, the locks, the 10 Monero confirmations, and the automatic sweep into the local wallet. The total costs and recovery through a refund after the lock timeout were not recorded as completed results and remain to be verified. Atomic swaps can still be delayed, interrupted, or affected by fees and counterparty behavior, so these observations are not guarantees.

<a id="offline-nandi"></a>

## Grab Your Password

Only after you’ve paid, contact me on Telegram to request the password for the next chapter.

## Chapter 8: Apocalyptic AI

What happens to your research when the network goes dark? Meet Nandi, a vision for personal AI that keeps knowledge within reach, even offline.

[Preview the book unlock demo](index.html#nandi)

## A Personal Security Routine

**Before:** Update your device and apps. Confirm the recipient or website through a trusted source. Decide what information is necessary and what could happen if it were exposed.

**During:** Slow down around urgent requests. Check URLs and addresses. Do not disclose passwords, one-time codes, or recovery phrases. Use a separate verification channel for unusual requests involving money or confidential information.

**After:** Sign out of shared devices, remove old linked devices, and store records or backups securely. If you suspect a compromise, use a trusted device to change affected passwords, revoke active sessions, contact the relevant service through official channels, and document what happened.

## Glossary

- **Anonymity:** Difficulty linking an activity to a particular person.
- **End-to-end encryption:** Protection intended to keep message contents readable only by the communicating endpoints.
- **Metadata:** Information about a communication, such as participants, timing, duration, or device details.
- **Onion service:** A service reachable through Tor using a `.onion` address.
- **Recovery phrase:** A sequence of words that can restore access to a cryptocurrency wallet.
- **Threat model:** A practical description of what you want to protect, from whom, and why.
- **Tor:** A network that routes traffic through multiple relays to make tracking a connection more difficult.
