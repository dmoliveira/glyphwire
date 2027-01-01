"""Offline paired analysis of policy completeness and instruction size."""

import json
import sys
from collections import Counter
from pathlib import Path

from scripts.evaluate_efficiency import compare_results

from ..shape24.report import metrics
from .cases import OUT, TASKS, require
from .grade import scored
from .study import ARMS, MODELS, short_jobs

ALL = (*ARMS, "short-prose", "short-compact")
PAIRS = (
    ("brief", "prose"),
    ("brief", "compact"),
    ("prose", "compact"),
    ("prose", "short-prose"),
    ("compact", "short-compact"),
    ("short-prose", "short-compact"),
    ("prose", "short-compact"),
)


def records(root=OUT):
    return [*scored(root), *scored(root / "short", short_jobs)]


def totals(rows):
    data = list(map(metrics, rows))
    counts = {
        k: round(sum(x[k] for x in data), 6)
        for k in (
            "passed",
            "turns",
            "prompt_tokens",
            "cached_prompt_tokens",
            "completion_tokens",
            "elapsed_seconds",
        )
    }
    return counts | dict(
        n=len(rows),
        other_order=[
            r["task"] + "/" + r["model"] for r in rows if not r["passed"] and r["matched_orders"]
        ],
        tokens=counts["prompt_tokens"] + counts["completion_tokens"],
        failed_cases=sum(len(r["failed"]) for r in rows),
        failures=dict(Counter("+".join(r["groups"]) for r in rows if r["groups"])),
        status=dict(Counter(r["status"] for r in rows)),
    )


def compare(left, right):
    a, b = [{x["task_id"]: x for x in map(metrics, group)} for group in (left, right)]
    efficiency = compare_results(
        dict(baseline=list(a.values()), candidate=list(b.values())), compact=True
    )

    def names(fn):
        return [k for k in a if fn(a[k], b[k])]

    def tokens(row):
        return row["prompt_tokens"] + row["completion_tokens"]

    x, y = totals(left), totals(right)

    def saved(key):
        return round(100 * (1 - y[key] / x[key]), 3)

    return dict(
        saved=saved("tokens"),
        input_saved=saved("prompt_tokens"),
        seconds_saved=saved("elapsed_seconds"),
        fewer=len(names(lambda i, j: tokens(i) > tokens(j))),
        lost=names(lambda i, j: i["passed"] and not j["passed"]),
        gained=names(lambda i, j: j["passed"] and not i["passed"]),
        extra=names(lambda i, j: j["passed"] >= i["passed"] and j["turns"] > i["turns"]),
        efficiency=efficiency,
    )


def analyze(root=OUT):
    data = records(root)
    by = {a: [r for r in data if r["arm"] == a] for a in ALL}
    require(all(len(rs) == 24 for rs in by.values()), "jobs")

    def breakdown(fn):
        return {a: totals([r for r in rs if fn(r)]) for a, rs in by.items()}

    return dict(
        totals=breakdown(lambda r: True),
        models={m: breakdown(lambda r, m=m: r["model"] == m) for m in MODELS},
        families={
            kind: breakdown(lambda r, kind=kind: TASKS[r["task"]][0] == kind)
            for kind in ("pick", "chain")
        },
        pairs={a + "/" + b: compare(by[a], by[b]) for a, b in PAIRS},
    )


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] != "--check" else OUT
    path = root / "summary.json"
    data = analyze(root)
    if "--check" in sys.argv:
        require(json.loads(path.read_text()) == data, "summary")
    else:
        path.write_text(json.dumps(data, indent=2) + "\n")
    for k, r in data["totals"].items():
        print(k, r["passed"], r["tokens"], r["failures"])
