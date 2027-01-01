"""Package the offline dashboard, printable card, draft and attribution files."""

import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .cases import OUT, SITES

ARCHIVE = OUT / "glyphwire-20.zip"


def files():
    for name in ("index.html", "card.png", "card.pdf", "linkedin.txt"):
        yield name, (OUT / name).read_bytes()
    for repo in sorted(s[0].split("/")[-1] for s in SITES.values()):
        path = f"licenses/{repo}.txt"
        yield path, (OUT / path).read_bytes()
    yield "LICENSE", Path("LICENSE").read_bytes()


def verify():
    with ZipFile(ARCHIVE) as z:
        expected = dict(files())
        if z.namelist() != list(expected) or any(z.read(k) != v for k, v in expected.items()):
            raise ValueError("bundle does not match public assets")
    print("Offline download verified", ARCHIVE)


if __name__ == "__main__":
    if "--check" not in sys.argv:
        with ZipFile(ARCHIVE, "w") as z:
            for name, content in files():
                info = ZipInfo(name)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=9)
    verify()
