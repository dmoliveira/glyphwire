"""Replay the logged sessions. No execution of proposals."""

import json
import sys
from collections import Counter
from pathlib import Path

from scripts.evaluate_efficiency import compare_results

from .grade import scored
from .study import ARMS, CONTROLS, MODELS, OUT, compact_jobs, require

ALL = (*ARMS, "compact")


def metrics(r):
    return dict(
        task_id=r["task"] + "/" + r["model"],
        turns=len(r["steps"]),
        tool_calls=r["calls"],
        passed=r["passed"],
        prompt_tokens=sum(a for a, b in r["steps"]),
        cached_prompt_tokens=sum(b for a, b in r["steps"]),
        completion_tokens=r["output"],
        elapsed_seconds=r["seconds"],
        session_prompts=[r["steps"]],
    )


def total(rows):
    data = list(map(metrics, rows))
    out = {
        k: round(sum(r[k] for r in data), 6)
        for k in (
            "passed",
            "turns",
            "prompt_tokens",
            "cached_prompt_tokens",
            "completion_tokens",
            "elapsed_seconds",
        )
    }
    counts = Counter(r["status"] for r in rows)
    return out | dict(
        n=len(data),
        tokens=out["prompt_tokens"] + out["completion_tokens"],
        status=dict(counts),
        reserved_only=sum(
            r["status"] == "behavior" and all(min(v) >= 7 for v in r["misses"].values())
            for r in rows
            if r["task"] not in CONTROLS
        ),
    )


def compare(left, right):
    a = {v["task_id"]: v for v in map(metrics, left)}
    b = {v["task_id"]: v for v in map(metrics, right)}
    efficiency = compare_results(
        dict(baseline=list(a.values()), candidate=list(b.values())), compact=True
    )
    x, y = total(left), total(right)

    def ids(fn):
        return [k for k in a if fn(a[k], b[k])]

    def tokens(r):
        return r["prompt_tokens"] + r["completion_tokens"]

    return dict(
        saved=round(100 * (1 - y["tokens"] / x["tokens"]), 3),
        fewer=len(ids(lambda i, j: tokens(i) > tokens(j))),
        lost=ids(lambda i, j: i["passed"] and not j["passed"]),
        gained=ids(lambda i, j: j["passed"] and not i["passed"]),
        extra=ids(lambda i, j: j["passed"] >= i["passed"] and j["turns"] > i["turns"]),
        input_deltas=dict(Counter(str(b[k]["prompt_tokens"] - a[k]["prompt_tokens"]) for k in a)),
        efficiency=efficiency,
    )


def records(root=OUT):
    return [*scored(root), *scored(root / "compact", compact_jobs)]


def analyze(root=OUT):
    result = {}
    data = records(root)
    for group, shared, n in [("batch", False, 24), ("joint", True, 6)]:
        by = {
            a: [r for r in data if (r["task"] in CONTROLS) == shared and r["arm"] == a] for a in ALL
        }
        require(all(len(rs) == n for rs in by.values()), "pairs")
        result[group] = dict(
            totals={a: total(v) for a, v in by.items()},
            models={
                m: {a: total([r for r in v if r["model"] == m]) for a, v in by.items()}
                for m in MODELS
            },
            pairs={
                a + "-" + b: compare(by[a], by[b])
                for a, b in [
                    ("object", "schema"),
                    ("array", "schema"),
                    ("schema", "compact"),
                    ("array", "compact"),
                ]
            },
        )
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] != "--check" else OUT
    path = root / "summary.json"
    result = analyze(root)
    if "--check" in sys.argv:
        require(json.loads(path.read_text()) == result, "summary changed")
    else:
        path.write_text(json.dumps(result, indent=2) + "\n")
    for name, g in result.items():
        for a, v in g["totals"].items():
            print(name, a, v["passed"], v["tokens"], v["status"])
