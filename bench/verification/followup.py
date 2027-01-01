"""Replay fresh residual requests against the full single-pass observations."""

import argparse
import json
from pathlib import Path

from glyphwire._json import load

from ..dispatch.report import compare
from .report import read_call, score, table
from .residual import route
from .study import MODELS, OUT, cases, evidence, schedule


def restore(rows, call):
    labels, rest = route(rows)
    inferred = iter(read_call(call, rest))
    return [a if a is not None else next(inferred) for a in labels]


def summarize(raw, baseline=OUT / "trials.jsonl"):
    inputs = {k: evidence(v) for k, v in cases().items()}
    rows = []
    changes = []
    base = baseline.read_text().splitlines()
    for p, x, y in zip(schedule(), base, raw.splitlines(), strict=True):
        a, b = load(x), load(y)
        if (
            not p.items() <= a.items()
            or not p.items() <= b.items()
            or not 0 <= b["routing"] < float("inf")
        ):
            raise ValueError("schedule or timing drift")
        packet = inputs[p["task"]]
        truth = [s["truth"] for _, s in cases()[p["task"]]]
        before = read_call(a["first"], packet)
        after = restore(packet, b["first"])
        for s, t, left, right in zip(packet, truth, before, after, strict=True):
            if left != right:
                changes.append(
                    dict(**p, id=s[0], file=s[1], line=s[5], expected=t, before=left, after=right)
                )
        rows.append(score(a, "single", before, [a["first"]], truth))
        rows.append(score(b, "name_first", after, [b["first"]], truth))

    def group(rs):
        result = table(rs, ("single", "name_first"))
        for fields in result.values():
            del fields["lost"], fields["caught"]
        return result

    models = {m: group([r for r in rows if r["model"] == m]) for m in MODELS}
    comparison = compare(rows, "single", "name_first")
    lost = sum(x["before"] == x["expected"] for x in changes)
    introduced = sum(x["after"] is not None and x["after"] != x["expected"] for x in changes)
    return dict(
        eligible=not (lost or introduced or comparison["extra_requests"])
        and all(g["name_first"]["tokens"] < g["single"]["tokens"] for g in models.values()),
        speed=comparison["time_ci"][0] > 0
        and all(g["name_first"]["seconds"] < g["single"]["seconds"] for g in models.values()),
        totals=group(rows),
        models=models,
        groups={
            name: group([r for r in rows if r["task"].startswith("repeat-") == repeat])
            for name, repeat in (("Repeated", True), ("New", False))
        },
        batches={t: group([r for r in rows if r["task"] == t]) for t in inputs},
        comparison=comparison,
        lost=lost,
        introduced=introduced,
        changes=changes,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=OUT / "trials.jsonl")
    parser.add_argument("--residual", type=Path, default=OUT / "residual.jsonl")
    args = parser.parse_args()
    print(json.dumps(summarize(args.residual.read_text(), args.baseline), indent=2))
