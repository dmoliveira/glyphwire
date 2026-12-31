"""Descriptive sensitivity analysis. Drop an entire issue for both models at a time."""

import json
from pathlib import Path
from statistics import median

from ..stats import saving
from .report import ARCHIVE, OUT, PAIRS, TASKS, analyze


def sensitivity(rows):
    output = {}
    for a, b in PAIRS:

        def times(arm):
            return {(r["task"], r["model"]): r["seconds"] for r in rows if r["arm"] == arm}

        base, candidate = times(a), times(b)
        if base.keys() != candidate.keys():
            raise ValueError("missing match")
        values = {}
        for task in TASKS:
            sums = [sum(t for (k, _), t in arm.items() if k != task) for arm in (base, candidate)]
            values[task] = saving(*sums)
        output[f"{b}_vs_{a}"] = dict(
            median_seconds_saved=round(median(base[k] - candidate[k] for k in base), 4),
            leave_one_issue_out_percent_saved=values,
        )
    return output


if __name__ == "__main__":
    report, rows = analyze(Path(OUT / "trials.jsonl").read_bytes())
    if report["sha256"] != ARCHIVE:
        raise ValueError("archive changed")
    print(json.dumps(sensitivity(rows), indent=2))
