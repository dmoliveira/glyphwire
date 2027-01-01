"""Matched tool-session analysis. Cache reads are observations, not billing estimates."""

import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

from scripts.evaluate_efficiency import compare_results

from ..fallback.cases import SITES, TASKS
from ..shape24.report import metrics
from ..stats import percentile
from .grade import scored
from .index import OUT
from .study import ARMS, MODELS, require


def details(r):
    m = metrics(r)
    n = m["prompt_tokens"] + r["output"]
    return m | dict(
        tokens=n,
        uncached=n - m["cached_prompt_tokens"],
        first=r["steps"][0][0],
        later=m["prompt_tokens"] - r["steps"][0][0],
        cache_job=int(m["cached_prompt_tokens"] > 0),
        checks=r["checks"],
        retry=int(r["checks"] == 2),
        clean=r["clean"],
        project=TASKS[r["task"]]["repo"],
        model=r["model"],
        status=r["status"],
        tool_seconds=r["tool_seconds"],
        other_seconds=r["seconds"] - r["tool_seconds"],
    )


def totals(data):
    fields = (
        "passed",
        "tokens",
        "uncached",
        "prompt_tokens",
        "first",
        "later",
        "completion_tokens",
        "cached_prompt_tokens",
        "cache_job",
        "turns",
        "tool_calls",
        "checks",
        "retry",
        "clean",
        "elapsed_seconds",
        "tool_seconds",
        "other_seconds",
    )
    return dict(
        n=len(data),
        status=dict(Counter(r["status"] for r in data)),
        **{k: round(sum(r[k] for r in data), 6) for k in fields},
    )


def savings(a, b):
    return round(100 * (1 - b / a), 3)


def compare(pairs):
    if not pairs:
        return None
    left, right = (totals(list(v)) for v in zip(*pairs, strict=True))

    def ids(test):
        return [a["task_id"] for a, b in pairs if test(a, b)]

    return dict(
        baseline=left,
        candidate=right,
        delta={
            k: savings(left[k], right[k])
            for k in (
                "tokens",
                "uncached",
                "prompt_tokens",
                "completion_tokens",
                "elapsed_seconds",
                "other_seconds",
            )
            if left[k]
        },
        lost=ids(lambda a, b: a["passed"] and not b["passed"]),
        gained=ids(lambda a, b: b["passed"] and not a["passed"]),
        extra=ids(lambda a, b: b["turns"] > a["turns"] and b["passed"] >= a["passed"]),
        fewer=len(ids(lambda a, b: b["tokens"] < a["tokens"])),
        faster=len(ids(lambda a, b: b["elapsed_seconds"] < a["elapsed_seconds"])),
        input_deltas=dict(Counter(str(b["first"] - a["first"]) for a, b in pairs)),
    )


def intervals(pairs):
    # Exact weighted bootstrap over project multiplicities rather than random sampling.
    buckets = Counter(tuple(sorted(seq)) for seq in product(range(len(SITES)), repeat=len(SITES)))
    groups = [[(a, b) for a, b in pairs if a["project"] == p] for p in SITES]

    def interval(key):
        costs = [[sum(pair[i][key] for pair in group) for group in groups] for i in (0, 1)]
        values = []
        for ids, weight in buckets.items():
            values.extend([savings(*(sum(side[i] for i in ids) for side in costs))] * weight)
        return [percentile(values, q) for q in (0.025, 0.975)]

    return {k: interval(k) for k in ("tokens", "uncached", "elapsed_seconds")}


def split_paths(pairs):
    """Descriptive decomposition only. The intervention can change the path."""
    matched = [
        (x, y) for x, y in pairs if x["clean"] and y["clean"] and x["turns"] == y["turns"] == 4
    ]
    diverged = [(x, y) for x, y in pairs if (x, y) not in matched]
    if not matched:
        return None
    deltas = []
    for i in range(4):
        inputs = [(x["session_prompts"][0][i], y["session_prompts"][0][i]) for x, y in matched]
        deltas.append(
            dict(
                input_saved=sum(a - c for (a, b), (c, d) in inputs),
                cached_saved=sum(b - d for (a, b), (c, d) in inputs),
                by_pair=dict(Counter(str(a - c) for (a, b), (c, d) in inputs)),
            )
        )
    return dict(
        n=len(matched),
        turns=deltas,
        output_saved=sum(x["completion_tokens"] - y["completion_tokens"] for x, y in matched),
        other=compare(diverged),
        cache_groups={
            group: compare([(x, y) for x, y in matched if x["cache_job"] + y["cache_job"] == i])
            for i, group in enumerate(("neither", "one", "both"))
        },
    )


def analyze(root=OUT):
    data = list(scored(root))
    by = {arm: {metrics(r)["task_id"]: r for r in data if r["arm"] == arm} for arm in ARMS}
    require(all(len(g) == len(TASKS) * len(MODELS) for g in by.values()), "pairs")
    result = {}
    for a, b in (("standard", "short"), ("short", "receipt"), ("standard", "receipt")):
        pairs = [(details(r), details(by[b][k])) for k, r in by[a].items()]
        result[a + "/" + b] = compare(pairs) | dict(
            models={m: compare([(x, y) for x, y in pairs if x["model"] == m]) for m in MODELS},
            same_path=compare([(x, y) for x, y in pairs if x["clean"] and y["clean"]]),
            decomposition=split_paths(pairs),
            intervals=intervals(pairs),
            efficiency=compare_results(
                dict(
                    baseline=list(map(metrics, by[a].values())),
                    candidate=list(map(metrics, by[b].values())),
                ),
                compact=True,
            ),
        )
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] != "--check" else OUT
    path = root / "summary.json"
    result = analyze(root)
    if "--check" in sys.argv:
        require(json.loads(path.read_text()) == result, "report drift")
    else:
        path.write_text(json.dumps(result, indent=2) + "\n")
    for name, d in result.items():
        print(name, d["candidate"]["passed"], d["delta"], d["lost"], d["extra"])
