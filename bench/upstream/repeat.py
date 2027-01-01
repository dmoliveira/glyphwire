"""Reversed-order replication of the selected, ungrouped prompt variant."""

import json
from collections import Counter

from glyphwire._json import load

from .catalog import OUT, read
from .patches import identity
from .report import compare, intervals, paired, require, score, totals
from .study import MODELS, schedule

ARMS = ("whole", "body")


def section(rows):
    matches = paired(rows, *ARMS)
    comp = compare(matches)
    both = [(x, y) for x, y in matches if x["passed"] and y["passed"]]
    models = {m: totals([r for r in rows if r["model"] == m], ARMS) for m in MODELS}
    token_gate = (
        not comp["losses"]
        and not comp["extra_requests"]
        and all(
            t["body"][k] < t["whole"][k] for t in models.values() for k in ("tokens", "uncached")
        )
    )
    ci = intervals(matches)
    finished = ci if matches == both else intervals(both)
    speed = bool(
        token_gate
        and finished
        and finished["seconds"][0] > 0
        and all(
            sum(r["seconds"] for r, s in both if r["model"] == m)
            > sum(s["seconds"] for r, s in both if r["model"] == m)
            for m in MODELS
        )
    )
    return dict(
        totals=totals(rows, ARMS),
        models=models,
        comparison=comp,
        intervals=ci,
        same_intervals=finished,
        same_success=compare(both) if both else None,
        quality_and_tokens=token_gate,
        speed=speed,
        leave_one_project_out={
            repo: compare([(a, b) for a, b in matches if a["repo"] != repo])["saved"]
            for repo in sorted({r["repo"] for r in rows})
        },
    )


def analyze(primary, raw, grades):
    accepted = set(read("repeat-reviewed"))
    repeat = [
        score(p, load(r), load(g), accepted)
        for p, r, g in zip(schedule(True), raw.splitlines(), grades.splitlines(), strict=True)
    ]
    require({r["patch"] for r in repeat if r["valid"]} == accepted, "reviewed subset")
    first = [r for r in primary["rows"] if r["arm"] in ARMS]
    for r in first:

        def order(rows, model=r["model"], task=r["task"]):
            return [v["arm"] for v in rows if v["task"] == task and v["model"] == model]

        require(order(first) == order(repeat)[::-1], "order")
    a = section(first)
    b = section(repeat)
    # Separate block labels for matched accounting. Time resampling remains
    # clustered by original issue. Do not count the same issue as two bugs.
    matches = paired(first, *ARMS) + paired(repeat, *ARMS)
    joined = first + repeat
    both = [(r, s) for r, s in matches if r["passed"] and s["passed"]]
    return dict(
        inputs=[identity(raw), identity(grades)],
        first=a,
        second=b,
        repeatable=a["quality_and_tokens"] and b["quality_and_tokens"],
        speed=a["speed"] and b["speed"],
        combined=dict(
            totals=totals(joined, ARMS),
            models={m: totals([r for r in joined if r["model"] == m], ARMS) for m in MODELS},
            intervals=intervals(matches),
            same_intervals=intervals(both) if len(both) != len(matches) else None,
            matched=len(matches),
            both_passed=len(both),
            generation_wins=sum(s["generation"] < r["generation"] for r, s in matches),
            time_wins=sum(s["seconds"] < r["seconds"] for r, s in both),
        ),
        status=dict(Counter(r["status"] for r in repeat)),
        rows=repeat,
    )


if __name__ == "__main__":
    print(
        json.dumps(
            analyze(
                read("summary"),
                (OUT / "repeat.jsonl").read_text(),
                (OUT / "repeat-grades.jsonl").read_text(),
            ),
            indent=2,
        )
    )
