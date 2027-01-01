"""Exhaustive address resolution on fixture sites with oracle answers."""

import json
import sys
from collections import Counter

from .fixtures import OUT
from .labels import select
from .study import TASKS, candidates, dump, require, resolve


def analyze():
    counts = Counter()
    misses = []
    for k, t in TASKS.items():
        for i, v in enumerate(candidates(t), 1):
            counts["sites"] += 1
            options = {
                "line": resolve(t, "line", dump(v["line"])),
                "name": resolve(t, "name", dump(v["name"])),
                "typed": resolve(t, "typed", dump([v["name"], v["kind"]])),
                "sparse": select(t, "sparse", dump(v["line"])),
                "id": select(t, "id", dump(i)),
            }
            for a, hits in options.items():
                require(v in hits, "missing intended call")
                if hits == [v]:
                    counts[a] += 1
                else:
                    misses.append(
                        dict(task=k, ordinal=i, line=v["line"], format=a, count=len(hits))
                    )
    return dict(unique=dict(counts), ambiguities=misses)


if __name__ == "__main__":
    d = analyze()
    path = OUT / "controls.json"
    if "--check" in sys.argv:
        require(d == json.loads(path.read_text()), "controls")
    else:
        path.write_text(json.dumps(d, indent=2) + "\n")
    print(d["unique"])
