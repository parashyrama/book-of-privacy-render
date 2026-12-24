"""Render start wrapper: optionally run a local view-only Monero wallet, then the web server.

* MONERO_PRIMARY_ADDRESS / MONERO_VIEW_KEY unset  -> nothing changes: the server starts
  exactly as before and uses the external WALLET_RPC_URL (ngrok -> BasicSwapFresh).
* Both set and valid -> start monero-wallet-rpc on 127.0.0.1:18083 with a view-only wallet
  restored from those values, warm up subaddress indices from storage, point the server at
  http://127.0.0.1:18083/json_rpc, then start the server.
* Set but invalid, or the local wallet cannot start -> log a non-secret reason and fall
  back to the external WALLET_RPC_URL, so the site never goes down because of this.

Usage (render.yaml): python payment/render_start.py --reader --no-browser
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import view_wallet as vw  # noqa: E402


def stored_targets():
    try:
        import server
        state_dir = os.environ.get("STATE_DIR", "").strip()
        return vw.stored_max_minors(server.make_store(Path(state_dir) if state_dir else server.PRIVATE))
    except Exception as error:  # storage down: server-side collision guard still protects invoices
        vw.log(f"could not read stored subaddress indices ({type(error).__name__}); "
               "server will skip any index already stored in Turso")
        return None


def warm(wallet, targets):
    if not targets:
        return
    for account, target in sorted(targets.items()):
        with wallet.lock:
            current, created = wallet.warm_up_to(target, account)
        vw.log(f"subaddress warm-up: account {account} highest stored minor {target}, "
               f"wallet now at {current} (created {created})")


def start_view_wallet():
    if not vw.view_wallet_configured():
        vw.log("MONERO_VIEW_KEY not set; using external WALLET_RPC_URL.")
        return None
    try:
        wallet = vw.ViewWallet()
    except ValueError as error:
        vw.log(f"view-only wallet not configured correctly: {error} Falling back to external WALLET_RPC_URL.")
        return None
    try:
        wallet.start()
    except Exception as error:
        vw.log(f"could not start local view-only wallet ({error}). Falling back to external WALLET_RPC_URL.")
        try:
            wallet.stop_process()
        except Exception:
            pass
        return None
    targets = stored_targets()
    try:
        warm(wallet, targets)
    except Exception as error:
        vw.log(f"warm-up incomplete ({error}); server will skip stored indices.")
    wallet.export_env()

    def background():
        # Initial refresh, then retry warm-up if storage was unavailable at boot.
        wallet.refresh()
        pending = targets is None
        while pending and not wallet.stopping.wait(30):
            again = stored_targets()
            if again is not None:
                try:
                    warm(wallet, again)
                    pending = False
                except Exception as error:
                    vw.log(f"warm-up retry failed ({error})")
        wallet.supervise(lambda: stored_targets() or {})

    threading.Thread(target=background, name="view-wallet", daemon=True).start()
    return wallet


def main():
    wallet = start_view_wallet()
    server_cmd = [sys.executable, str(HERE / "server.py"), *sys.argv[1:]]
    child = subprocess.Popen(server_cmd)

    def forward(signum, _frame):
        if wallet:
            wallet.stopping.set()
        if child.poll() is None:
            child.send_signal(signum)

    signal.signal(signal.SIGTERM, forward)
    signal.signal(signal.SIGINT, forward)
    code = child.wait()
    if wallet:
        wallet.stopping.set()
        try:
            with wallet.lock:
                wallet.rpc_close()
                wallet.stop_process()
        except Exception:
            pass
    sys.exit(code)


if __name__ == "__main__":
    main()
