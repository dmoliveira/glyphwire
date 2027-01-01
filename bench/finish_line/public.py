"""Use only anonymously downloadable, revision-pinned MIT source for model reads."""

import json
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

from .cases import BUGS, source

REV = "768c799f7df544ce12cf97eec37ca883cfc58de2"
BASE = "https://raw.githubusercontent.com/dmoliveira/glyphwire/" + REV + "/"
FILE = Path("results/finish-line/public.json")


def fetch(path):
    with urlopen(BASE + path, timeout=25) as response:
        raw = response.read(100000)
    if raw != Path(path).read_bytes():
        raise ValueError("local file differs from public main: " + path)
    return path, raw


def manifest():
    paths = sorted({source(n).path for n in BUGS})
    with ThreadPoolExecutor(max_workers=4) as pool:
        files = dict(pool.map(fetch, paths))
    blocks = {}
    for name, (_, anchor, clean, bad, _) in BUGS.items():
        s = source(name)
        lines = files[s.path].decode().splitlines(keepends=True)
        # Slice the public download. Only a synthetic host-defined substitution
        # differs from the published function. Refuse a single byte of drift.
        start = s.start - 1
        snippet = "".join(lines[start : start + len(s.original.splitlines())])
        text = snippet.replace(anchor, anchor.replace(clean, bad))
        if snippet != s.original or text != s.text:
            raise ValueError("non-public snippet")
        blocks[name] = dict(file=s.path, start=s.start, body=text)
    return dict(
        base=BASE,
        license=BASE + "LICENSE",
        sha256={p: sha256(raw).hexdigest() for p, raw in files.items()},
        snippets=blocks,
    )


def inspect_pins():
    pins = json.loads(FILE.read_text())
    if pins["base"] != BASE or set(pins["snippets"]) != set(BUGS):
        raise ValueError("wrong fixture set")
    for path, digest in pins["sha256"].items():
        if sha256(Path(path).read_bytes()).hexdigest() != digest:
            raise ValueError("fixture file drift")
    for name, block in pins["snippets"].items():
        s = source(name)
        if block != dict(file=s.path, start=s.start, body=s.text) or s.path not in pins["sha256"]:
            raise ValueError("fixture mismatch")
    return pins["snippets"]


if __name__ == "__main__":
    facts = manifest()
    if FILE.exists():
        if json.loads(FILE.read_text()) != facts:
            raise ValueError("changed public material")
    else:
        FILE.write_text(json.dumps(facts, indent=2) + "\n")
    print(
        len(facts["sha256"]),
        "identical anonymous public files,",
        len(inspect_pins()),
        "bounded snippets",
    )
