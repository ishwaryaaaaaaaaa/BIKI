"""Download the two NCERT chapters, for a host that builds from GitHub.

The textbook is not in the repository, so it is fetched from NCERT at build time.
"""

import urllib.request
from pathlib import Path

from ingest import BOOKS

FOLDER = Path(__file__).parent.parent / "data" / "sources"
ADDRESS = "https://ncert.nic.in/textbook/pdf/"


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name in BOOKS:
        target = FOLDER / name
        if target.exists():
            print(f"{name}: already here")
            continue
        request = urllib.request.Request(ADDRESS + name,
                                         headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=120) as reply:
            content = reply.read()
        # A blocked request can return an error page with status 200
        if not content.startswith(b"%PDF"):
            raise SystemExit(f"{name}: NCERT did not send a PDF")
        target.write_bytes(content)
        print(f"{name}: {len(content) // 1024} KB")


if __name__ == "__main__":
    main()
