"""Analyze each policy on the same pairs. No generated code is run."""

import json
import sys
from itertools import product
from pathlib import Path

from scripts.evaluate_efficiency import compare_results

from ..fallback.cases import SITES, TASKS
from ..fallback.ledger import reference, require
from ..stats import percentile
from . import joint
from .index import OUT, read, route
from .study import MODELS, scored, selection, target

ARMS = ("demand", "eager", "selective")


def describe(r, opts):
    k = r["task"]
    if opts is None:
        wanted = [joint.IDS[joint.KEYS.index(x)] for x in k.split(",")]
        sure = len(selection(r["given"])) == 2
    else:
        wanted = [target(k, opts)]
        _, sure = route(TASKS[k], opts)
    given = selection(r["given"])
    reads = [j for x in r["reads"] for j in selection(x)]
    ok = set(given) == set(wanted)
    return dict(
        task_id=k + "/" + r["model"],
        passed=r["passed"],
        turns=len(r["steps"]),
        tool_calls=r["calls"],
        prompt_tokens=sum(x for x, _ in r["steps"]),
        cached_prompt_tokens=sum(x for _, x in r["steps"]),
        completion_tokens=r["output"],
        elapsed_seconds=r["seconds"],
        session_prompts=[r["steps"]],
        project=TASKS[k.split(",")[0]]["repo"],
        sure=sure,
        correct=ok,
        recovered=set(wanted) <= set(reads),
        duplicates=len(given + reads) - len(set(given + reads)),
        excerpts=len(given + reads),
        model=r["model"],
        arm=r["arm"],
        task=k,
    )


def totals(rows):
    vals = {
        k: round(sum(r[k] for r in rows), 6)
        for k in (
            "passed",
            "turns",
            "tool_calls",
            "excerpts",
            "duplicates",
            "prompt_tokens",
            "cached_prompt_tokens",
            "completion_tokens",
            "elapsed_seconds",
        )
    }
    return dict(**vals, n=len(rows), tokens=vals["prompt_tokens"] + vals["completion_tokens"])


def saving(a, b):
    return round(100 * (1 - b / a), 3)


def compare(pairs):
    a, b = zip(*pairs, strict=True)
    left, right = totals(a), totals(b)

    def ids(fn):
        return [x["task_id"] for x, y in pairs if fn(x, y)]

    return dict(
        demand=left,
        candidate=right,
        tokens=saving(left["tokens"], right["tokens"]),
        seconds=saving(left["elapsed_seconds"], right["elapsed_seconds"]),
        lost=ids(lambda x, y: x["passed"] and not y["passed"]),
        gained=ids(lambda x, y: y["passed"] and not x["passed"]),
        extra=ids(lambda x, y: y["passed"] >= x["passed"] and y["turns"] > x["turns"]),
        fewer=sum(
            y["prompt_tokens"] + y["completion_tokens"]
            < x["prompt_tokens"] + x["completion_tokens"]
            for x, y in pairs
        ),
        faster=sum(y["elapsed_seconds"] < x["elapsed_seconds"] for x, y in pairs),
    )


def uncertainty(pairs):
    sites = list(SITES)
    by_site = [compare([(x, y) for x, y in pairs if x["project"] == site]) for site in sites]

    def interval(metric):
        a, b = [[g[key][metric] for g in by_site] for key in ("demand", "candidate")]
        values = [
            saving(sum(a[i] for i in js), sum(b[i] for i in js))
            for js in product(range(len(a)), repeat=len(a))
        ]
        return [percentile(values, q) for q in (0.025, 0.975)]

    return dict(
        tokens=interval("tokens"),
        seconds=interval("elapsed_seconds"),
        omit={
            site: compare([(x, y) for x, y in pairs if x["project"] != site])["tokens"]
            for site in sites
        },
    )


def metrics(data):
    return [
        {
            k: r[k]
            for k in (
                "task_id",
                "passed",
                "turns",
                "tool_calls",
                "prompt_tokens",
                "cached_prompt_tokens",
                "completion_tokens",
                "elapsed_seconds",
                "session_prompts",
            )
        }
        for r in data.values()
    ]


def combined(root, arm="selective"):
    sides = {"demand": {}, arm: {}}
    for r in [*joint.scored(root), *joint.scored(root, "bundle")]:
        if r["arm"] not in sides:
            continue
        row = describe(r, None)
        sides[r["arm"]][row["task_id"]] = row
    a, b = sides.values()
    pairs = [(x, b[k]) for k, x in a.items()]
    return compare(pairs) | dict(
        efficiency=compare_results(dict(baseline=metrics(a), candidate=metrics(b)), compact=True),
        groups={
            kind: compare([(x, y) for x, y in pairs if ("rounding" not in x["task"]) == full])
            for kind, full in [("full", True), ("partial", False)]
        },
    )


def analyze(root=OUT):
    reference()
    options = read()
    arms = {a: {} for a in ARMS}
    for r in scored(root):
        row = describe(r, options[r["task"]])
        key = row["task_id"]
        arms[row["arm"]][key] = row
        if row["arm"] == ("eager" if row["sure"] else "demand"):
            arms["selective"][key] = row
    left = arms["demand"]
    result = {}
    for name in ARMS[1:]:
        pairs = [(x, arms[name][key]) for key, x in left.items()]
        require(len(pairs) == len(TASKS) * len(MODELS), "incomplete")

        result[name] = compare(pairs) | dict(
            interval=uncertainty(pairs),
            models={m: compare([(x, y) for x, y in pairs if x["model"] == m]) for m in MODELS},
            efficiency=compare_results(
                dict(baseline=metrics(left), candidate=metrics(arms[name])), compact=True
            ),
        )
    eager = arms["eager"]
    groups = {}
    for key, y in eager.items():
        group = ("literal" if y["sure"] else "weak") + ("-hit" if y["correct"] else "-miss")
        groups.setdefault(group, []).append((left[key], y))
    result["routing"] = {
        name: compare(v) | dict(read_target=sum(y["recovered"] for x, y in v))
        for name, v in groups.items()
    }
    result["joint"] = combined(root)
    result["bundle"] = combined(root, "bundle")
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] != "--check" else OUT
    data = analyze(root)
    path = root / "summary.json"
    if "--check" in sys.argv:
        require(json.loads(path.read_text()) == data, "summary drift")
    else:
        path.write_text(json.dumps(data, indent=2) + "\n")
    for arm in ARMS[1:]:
        print(arm, {k: v for k, v in data[arm].items() if k not in ("models", "efficiency")})
