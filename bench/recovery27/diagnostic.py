"""Post hoc single-case ablation. Never fed to models or counted in policy scores."""

import sys
from pathlib import Path

from glyphwire._json import dump, load

from ..fallback.ledger import outcome, require
from ..receipt26 import study as s
from ..receipt26.index import read


def probe(root, execute=False):
    file = root / "diagnostic.json"
    case = next(b for b in s.rows(root, 0) if b["first"]["task"] == "rounding")
    edits = load(case["keep"]["reply"])
    lines = dict(
        line.split("|", 1) for line in next(iter(read()["rounding"].values())).splitlines()
    )
    require(
        "isinstance(item, float)" in lines["1468"]
        and "isinstance(precision, int)" in lines["1469"],
        "source",
    )
    require(
        [(n, t.strip()) for n, t in edits if n in (1468, 1469)]
        == [(1469, "and isinstance(item, (int, float))")],
        "edit",
    )
    raw = dump([[1468 if n == 1469 else n, t] for n, t in edits])
    if execute:
        engine = s.Engine()
        results = [s.check(engine, "rounding", raw, hidden) for hidden in (False, True)]
    else:
        results = load(file.read_text())["checks"]
    for hidden, g in zip((False, True), results, strict=True):
        outcome(g, "rounding", raw, hidden)
    data = dict(
        model=s.MODELS[0], task="rounding", original=edits, relocated=load(raw), checks=results
    )
    if execute:
        file.write_text(dump(data) + "\n")
    else:
        require(load(file.read_text()) == data, "diagnostic")
    print([(g["check"], g["failed"]) for g in results])


if __name__ == "__main__":
    probe(Path(sys.argv[1]), "--execute" in sys.argv)
