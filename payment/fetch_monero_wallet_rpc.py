"""Build step: download the official Monero CLI release and keep only monero-wallet-rpc.

Verifies the SHA-256 published at https://www.getmonero.org/downloads/hashes.txt for
v0.18.5.5. Uses only the Python standard library (Render's build image may lack bzip2).
"""
import hashlib
import io
import sys
import tarfile
import urllib.request
from pathlib import Path

VERSION = "0.18.5.5"
URL = f"https://downloads.getmonero.org/cli/monero-linux-x64-v{VERSION}.tar.bz2"
SHA256 = "143522112e46ff2a878e96986302da732fa51a34411e4a3a75e75c3775f82978"
TARGET = Path(__file__).resolve().parent / "bin" / "monero-wallet-rpc"


def main():
    if TARGET.is_file() and "--force" not in sys.argv:
        print(f"{TARGET} already present")
        return
    with urllib.request.urlopen(URL, timeout=300) as response:
        data = response.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != SHA256:
        sys.exit(f"Monero CLI archive checksum mismatch: {digest}")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:bz2") as archive:
        member = next(m for m in archive.getmembers() if m.name.endswith("/monero-wallet-rpc") and m.isfile())
        blob = archive.extractfile(member).read()
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_bytes(blob)
    TARGET.chmod(0o755)
    print(f"installed {TARGET} ({len(blob)} bytes) from Monero v{VERSION}")


if __name__ == "__main__":
    main()
