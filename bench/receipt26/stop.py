"""Post hoc upper-layer accounting only. No cancellations or new model calls."""

import json
import sys

from .grade import scored
from .index import OUT
from .report import details, savings, totals
from .study import ARMS, require


def estimate(r):
    event = r["trace"][-1]
    require(len(r["steps"]) == r["calls"] + 1 and event["name"] == "check_patch", "unaligned")
    g = event["grade"]
    require(g["check"] == "evaluated" and not g["failed"] and r["hidden"] is not None, "unchecked")
    n, c = r["steps"][-1]
    return dict(removed=n, cached=c, fresh=n - c, passed=not r["hidden"]["failed"])


def analyze(root=OUT):
    results = {}
    data = list(scored(root))
    for arm in ARMS:
        group = [r for r in data if r["arm"] == arm]
        observed = totals(list(map(details, group)))
        replay = list(map(estimate, group))
        sums = {k: sum(x[k] for x in replay) for k in replay[0]}
        remaining = observed["tokens"] - sums["removed"]
        uncached = observed["uncached"] - sums["fresh"]
        results[arm] = sums | dict(
            tokens=remaining,
            uncached=uncached,
            token_savings=savings(observed["tokens"], remaining),
            uncached_savings=savings(observed["uncached"], uncached),
            remaining_turns=observed["turns"] - len(group),
            newly_included=[
                r["task"] + "/" + r["model"]
                for r, v in zip(group, replay, strict=True)
                if v["passed"] and not r["passed"]
            ],
        )
    return results


if __name__ == "__main__":
    data = analyze()
    path = OUT / "stop.json"
    if "--check" in sys.argv:
        require(json.loads(path.read_text()) == data, "stop replay drift")
    else:
        path.write_text(json.dumps(data, indent=2) + "\n")
    print(data)
