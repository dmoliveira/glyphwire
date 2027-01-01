"""Exploratory paired agreement on residual calls. Count each source site once."""

import json

from glyphwire._json import load

from .followup import restore
from .report import read_call, score, table
from .study import MODELS, OUT, cases, evidence, schedule


def agree(left, right):
    return [a if a == b else None for a, b in zip(left, right, strict=True)]


def replay():
    by_task = {}
    baseline = (OUT / "trials.jsonl").read_text().splitlines()
    residual = (OUT / "residual.jsonl").read_text().splitlines()
    for p, x, y in zip(schedule(), baseline, residual, strict=True):
        a, b = load(x), load(y)
        if not p.items() <= a.items() or not p.items() <= b.items():
            raise ValueError("schedule")
        by_task.setdefault(p["task"], []).append((a, b))
    rows = []
    changes = []
    for task, obs in by_task.items():
        batch = cases()[task]
        truth = [s["truth"] for _, s in batch]
        packet = evidence(batch)
        answers = []
        for arm, which, fn in (("full", 0, read_call), ("residual", 1, None)):
            calls = [pair[which]["first"] for pair in obs]
            if len(calls) != len(MODELS):
                raise ValueError("missing model")
            votes = agree(*[fn(c, packet) if fn else restore(packet, c) for c in calls])
            answers.append(votes)
            row = score(obs[0][which], arm, votes, calls, truth)
            if which:
                row["seconds"] += obs[0][which]["routing"]
            rows.append(row)
        for s, t, x, y in zip(packet, truth, *answers, strict=True):
            if x != y:
                changes.append(
                    dict(task=task, id=s[0], file=s[1], line=s[5], expected=t, full=x, residual=y)
                )

    def group(rs):
        return {
            k: {f: v for f, v in r.items() if f not in ("lost", "caught")}
            for k, r in table(rs, ("full", "residual")).items()
        }

    return dict(
        totals=group(rows),
        groups={
            name: group([r for r in rows if r["task"].startswith("repeat-") == repeat])
            for name, repeat in (("Repeated", True), ("New", False))
        },
        changes=changes,
    )


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
