"""Out-of-sample representation check, with no model inference."""

import json
from collections import Counter, defaultdict
from pathlib import Path

from ..discovery.scan import WHEELS, wheel
from .study import HEADERS, costs, evidence, render, select

PINS = json.loads(Path(__file__).with_name("pins.json").read_text())


def audit(name):
    data = wheel(name)
    recs = [r for r in data["records"] if len(r["choices"]) > 1]
    totals = Counter()
    collisions = 0
    sizes = []
    for i in range(0, len(recs), 14):
        group = recs[i : i + 14]
        refs = defaultdict(set)
        for r in group:
            key = (r["file"], r["fn"], r["value"], tuple(r["known"]), tuple(r["choices"]))
            refs[key].add(r["truth"])
        collisions += sum(len(v) > 1 for v in refs.values())
        rows = evidence([(name, r) for r in group])
        layout, _ = select(rows, "adaptive")
        prices = {k: costs(render(rows, k)) for k in HEADERS}
        for j in range(2):
            totals["flat" + str(j)] += prices["flat"][j]
            totals["selected" + str(j)] += prices[layout][j]
        sizes.append(dict(n=len(group), layout=layout, costs=prices))
    hints = [r for r in recs if r["value"] in r["choices"]]
    return dict(
        scan=data["counts"],
        collisions=collisions,
        hints=len(hints),
        wrong_hints=sum(r["value"] != r["truth"] for r in hints),
        tokens=totals,
        batches=sizes,
    )


if __name__ == "__main__":
    WHEELS.update(PINS)
    print(json.dumps({n: audit(n) for n in PINS}, indent=2))
