"""Download the two NCERT chapters, for a host that builds from GitHub.

The textbook is not in the repository, so it is fetched from NCERT at build time.

NCERT's server can fail certificate checks on Linux hosts ("unable to get local
issuer certificate"). Only in that case the download is repeated without the
check. Either way a file is kept only if its SHA-256 matches the copy this
project was built and evaluated on, so an altered file is never used.
"""

import hashlib
import ssl
import urllib.error
import urllib.request
from pathlib import Path

from ingest import BOOKS

FOLDER = Path(__file__).parent.parent / "data" / "sources"
ADDRESS = "https://ncert.nic.in/textbook/pdf/"
EXPECTED = {
    "iesc104.pdf": "9a9299f272e2e760b7b58e4ecbf697fd65e51ab0fe181d55c0aff8ce4d19e8a4",
    "iesc106.pdf": "29b329c7508ffa12ef5114ebe0c9f5602414981aacb7075de37a7869c12351b9",
}


def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=120) as reply:
            return reply.read()
    except urllib.error.URLError as error:
        if not isinstance(error.reason, ssl.SSLCertVerificationError):
            raise
    print("Certificate check failed; relying on the file fingerprint instead.")
    unchecked = ssl.create_default_context()
    unchecked.check_hostname = False
    unchecked.verify_mode = ssl.CERT_NONE
    with urllib.request.urlopen(request, timeout=120, context=unchecked) as reply:
        return reply.read()


def matches(name, content):
    return hashlib.sha256(content).hexdigest() == EXPECTED[name]


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name in BOOKS:
        target = FOLDER / name
        if target.exists() and matches(name, target.read_bytes()):
            print(f"{name}: already here")
            continue
        content = download(ADDRESS + name)
        if not matches(name, content):
            raise SystemExit(
                f"{name}: the downloaded file differs from the expected copy "
                "(NCERT may have updated it, or sent an error page)."
            )
        target.write_bytes(content)
        print(f"{name}: {len(content) // 1024} KB")


if __name__ == "__main__":
    main()
