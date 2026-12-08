"""Download the two NCERT chapters, for a host that builds from GitHub.

The textbook is not in the repository, so it is fetched from NCERT at build time.

Two things go wrong from cloud hosts, and both are handled:
- NCERT's certificate can fail verification ("unable to get local issuer
  certificate"). Only then is the check skipped.
- The server can cut a download partway. The next try asks for the rest.
Either way a file is kept only if its SHA-256 matches the copy this project was
built and evaluated on, so an altered or damaged file is never used.
"""

import hashlib
import http.client
import ssl
import time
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
MAX_FAILURES = 8  # tries in a row that bring nothing new
WAIT_SECONDS = 2


def open_url(request):
    try:
        return urllib.request.urlopen(request, timeout=60)
    except urllib.error.URLError as error:
        if not isinstance(error.reason, ssl.SSLCertVerificationError):
            raise
    print("Certificate check failed; relying on the file fingerprint instead.")
    unchecked = ssl.create_default_context()
    unchecked.check_hostname = False
    unchecked.verify_mode = ssl.CERT_NONE
    return urllib.request.urlopen(request, timeout=60, context=unchecked)


def download(url):
    """Return the whole file, resuming after every interruption."""
    got = bytearray()
    best = failures = 0  # most bytes held so far; tries since that grew
    while True:
        headers = {"User-Agent": "Mozilla/5.0"}
        if got:
            headers["Range"] = f"bytes={len(got)}-"
        try:
            with open_url(urllib.request.Request(url, headers=headers)) as reply:
                if reply.status != 206:  # the server sent the whole file again
                    got.clear()
                while block := reply.read(65536):
                    got += block
                if not reply.length:  # nothing still owed
                    return bytes(got)
        except http.client.IncompleteRead as error:
            got += error.partial
        except (OSError, http.client.HTTPException) as error:
            print(f"  connection problem: {error}")
        failures = 0 if len(got) > best else failures + 1
        best = max(best, len(got))
        if failures >= MAX_FAILURES:
            raise SystemExit(f"Gave up on {url} after {len(got) // 1024} KB")
        print(f"  have {len(got) // 1024} KB, asking for the rest...")
        time.sleep(WAIT_SECONDS)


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
