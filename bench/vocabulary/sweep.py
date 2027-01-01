"""Offline follow-up on every supported call, without ranking by repeat count."""

import json
from collections import Counter, defaultdict

from glyphwire._json import dump, load

from .codec import HEADER, LEGEND, PREFIX, choose, costs, grouped, render
from .study import corpus, snapshot


def restore(text):
    """Reconstruct the exact input order using the stable, contiguous IDs."""
    if not text.startswith(PREFIX):
        raise ValueError("prefix")
    first, *lines = text[len(PREFIX) :].split("\n")
    targets = load(first)
    if len(lines) == 1 and lines[0].startswith("By callee, rows [ID,positional count]: "):
        groups = load(lines[0].split(": ", 1)[1])
        rows = sorted([i, n, c] for n, group in groups.items() for i, c in group)
    else:
        legend = {}
        if len(lines) == 2 and lines[0].startswith(LEGEND.strip()):
            legend = load(lines.pop(0).split(": ", 1)[1])
        if len(lines) != 1 or not lines[0].startswith(HEADER.strip()):
            raise ValueError("header")
        rows = [[i, legend.get(n, n), c] for i, n, c in load(lines[0].split(": ", 1)[1])]
    if [r[0] for r in rows] != list(range(1, len(rows) + 1)):
        raise ValueError("row IDs")
    return targets, rows


def select(targets, rows):
    """Choose the largest guaranteed prompt reduction under both encodings."""
    plain = render(targets, rows, {})
    base = costs(plain)
    candidates = {"plain": plain, "grouped": grouped(targets, rows)}
    mapping = choose(targets, rows)
    if mapping:
        candidates["adaptive"] = render(targets, rows, mapping)

    def gain(key):
        return min(a - b for a, b in zip(base, costs(candidates[key]), strict=True))

    key = max(candidates, key=gain)
    best = candidates[key]
    if dump(restore(best)) != dump([targets, rows]):
        raise ValueError("lossy packet")
    return key, best


def batches():
    files = defaultdict(list)
    for (_, name), sites in corpus().items():
        for p, line, col, n in sites:
            files[p].append((line, col, name, n))
    for path, items in sorted(files.items()):
        items.sort()
        for start in range(0, len(items), 32):
            part = items[start : start + 32]
            rows = [[i, name, n] for i, (_, _, name, n) in enumerate(part, 1)]
            targets = list(dict.fromkeys(name for _, name, _ in rows))[:3]
            yield path, start, targets, rows


def sweep():
    trials = []
    for path, start, t, r in batches():
        plain = render(t, r, {})
        before = costs(plain)
        key, best = select(t, r)
        trials.append(
            dict(
                path=path,
                start=start,
                count=len(r),
                choice=key,
                plain=before,
                selected=costs(best),
                grouped=costs(grouped(t, r)),
            )
        )
    return dict(
        files=len(snapshot()),
        nonempty=len({x["path"] for x in trials}),
        rows=sum(x["count"] for x in trials),
        batches=len(trials),
        choices=Counter(x["choice"] for x in trials),
        totals={
            k: [sum(x[k][i] for x in trials) for i in range(2)]
            for k in ("plain", "grouped", "selected")
        },
        trials=trials,
    )


if __name__ == "__main__":
    print(json.dumps(sweep(), indent=2))
