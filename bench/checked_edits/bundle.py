"""Deterministic offline kit with the original source notices."""

import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .sources import OUT, read
from .trial import require

ARCHIVE = OUT / "glyphwire-21.zip"


def files():
    for name in ("index.html", "card.png", "card.pdf", "linkedin.txt", "NOTICES.md"):
        yield name, (OUT / name).read_bytes()
    notices = {row["path"] for p in read("pins").values() for row in p["notices"].values()}
    for path in sorted(notices):
        yield path, (OUT / path).read_bytes()
    yield "LICENSE", Path("LICENSE").read_bytes()


def verify():
    with ZipFile(ARCHIVE) as z:
        expected = dict(files())
        require(
            z.namelist() == list(expected) and all(z.read(k) == v for k, v in expected.items()),
            "inconsistent ZIP",
        )
    print("Offline archive verified", ARCHIVE)


if __name__ == "__main__":
    if "--check" not in sys.argv:
        with ZipFile(ARCHIVE, "w") as z:
            for name, data in files():
                info = ZipInfo(name)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    verify()
