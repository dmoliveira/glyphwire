"""Collect separate Short fallback sessions only after failed local Host checks."""

import sys
from pathlib import Path

from glyphwire._json import dump, load

from ..receipt26 import host
from ..receipt26 import study as s
from ..receipt26.index import read
from .study import jobs


def selected(root):
    for m in range(2):
        for (meta, dev, p, _), block in zip(jobs(m), s.rows(root, m), strict=True):
            require_match = meta.items() <= block["short"].items()
            s.require(require_match, "order")
            if not host.local(block["first"]):
                yield meta, dev, p


def live(root):
    engine = s.Engine()
    files = read()
    path = root / "rescue.jsonl"
    done = [load(line) for line in path.read_text().splitlines()] if path.exists() else []
    with s.connected() as c, path.open("a") as out:
        for i, (meta, dev, p) in enumerate(selected(root)):
            if i < len(done):
                s.require(meta.items() <= done[i].items(), "prefix")
                continue
            r = s.trial(c, engine, meta, p, dev, files[meta["task"]])
            print(dump(r), file=out, flush=True)
            print(meta["task"], meta["model"], r["calls"], flush=True)


if __name__ == "__main__":
    live(Path(sys.argv[1]))
