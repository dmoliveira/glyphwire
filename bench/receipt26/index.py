"""Build a bounded definition lookup from authenticated Study 20 package snapshots."""

import json
import sys
from pathlib import Path

from ..fallback.cases import TASKS, WORK
from ..fallback.guest import validate
from ..fallback.ledger import require
from ..fallback.protocol import PINS, view
from ..upstream.prepare import snippet

OUT = Path("results/receipt26")


def build(k):
    pin = PINS[k]
    root = WORK / "base" / k
    validate(root, pin["base"])
    name = TASKS[k]["symbol"]
    hits = {}
    for path in sorted(pin["base"]):
        if not path.endswith(".py"):
            continue
        text = (root / path).read_text()
        if "def " + name.split(".")[-1] + "(" not in text:
            continue
        try:
            s = snippet(text, name)
        except ValueError:
            continue
        hits[path] = "\n".join(
            f"{i}|{line}" for i, line in enumerate(s["body"].splitlines(), s["start"])
        )
    require(hits.get(pin["source"].removeprefix("src/")) == view(k, "full"), k)
    return hits


def read():
    return json.loads((OUT / "sources.json").read_text())


if __name__ == "__main__":
    data = {k: build(k) for k in TASKS}
    if "--check" in sys.argv:
        require(data == read(), "drift")
    else:
        (OUT / "sources.json").write_text(json.dumps(data, indent=2) + "\n")
    for k, paths in data.items():
        print(k, list(paths))
