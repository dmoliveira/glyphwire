"""Exploratory timing sensitivity using one cluster per independent CI question."""

import json
from itertools import product
from random import Random

from glyphwire._json import load

from ..stats import interval
from .data import OUT
from .handoff import schedule


def audit():
    pairs = {}
    raw = (OUT / "consumers.jsonl").read_text().splitlines()
    for (p, page, source), line in zip(schedule(), raw, strict=True):
        r = load(line)
        totals = pairs.setdefault(page.key, [0.0, 0.0])
        totals[int(p["arm"] == "words")] += r["elapsed"] + source["elapsed"]
    records = [
        (dict(task_id=k, elapsed_seconds=a), dict(task_id=k, elapsed_seconds=b))
        for k, (a, b) in sorted(pairs.items())
    ]
    diffs = [x - y for x, y in pairs.values()]
    observed = abs(sum(diffs))
    flips = [
        abs(sum(s * d for s, d in zip(signs, diffs, strict=True)))
        for signs in product((-1, 1), repeat=len(diffs))
    ]
    n = 100000
    rng = Random(2143)
    alt = []
    values = list(pairs.values())
    for _ in range(n):
        sample = rng.choices(values, k=len(values))
        alt.append(100 * (1 - sum(y for x, y in sample) / sum(x for x, y in sample)))
    alt.sort()
    return dict(
        bootstrap_draws=n,
        second_seed=2143,
        second_interval=[round(alt[i], 3) for i in (2499, 97499)],
        two_sided_sign_flip=sum(t >= observed - 1e-9 for t in flips) / len(flips),
        permutations=len(flips),
        leave_one_out_intervals={
            a["task_id"]: interval(records[:i] + records[i + 1 :])
            for i, (a, _) in enumerate(records)
        },
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
