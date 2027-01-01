"""Validate the observations and reconstruct answers from source locations."""

import ast
import json
import sys
from functools import cache
from pathlib import Path

from glyphwire._json import load

from ..dispatch.report import compare
from .codec import choose, costs, render
from .study import ARMS, MODELS, OUT, digest, exact, packet, prompt, schedule, snapshot


@cache
def by_location(path):
    tree = ast.parse(snapshot()[path])
    return {
        (n.lineno, n.col_offset, ast.unparse(n.func)): len(n.args)
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
    }


def verify(data):
    best = {}
    for pos, ((i, name, count), (path, line, col)) in enumerate(
        zip(data["rows"], data["locations"], strict=True), 1
    ):
        actual = by_location(path)[line, col, name]
        if i != pos or actual != count:
            raise ValueError("source drift")
        best[name] = max(best.get(name, (-1, 0)), (actual, -i))
    if [-best[n][1] for n in data["targets"]] != data["expected"]:
        raise ValueError("answer drift")


def inspect_task(task):
    data = packet(task)
    verify(data)
    targets, rows = data["targets"], data["rows"]
    all_names = sorted({n for _, n, _ in rows})
    fixed = dict(zip(all_names, "ABCD", strict=True))
    if set(fixed) & set(fixed.values()):
        raise ValueError("collision")
    estimates = {a: costs(prompt(data, a)) for a in ARMS}
    estimates["fixed"] = costs(render(targets, rows, fixed))
    return data | dict(aliases=choose(targets, rows), estimates=estimates)


def score(r, data):
    if (
        r["hash"] != digest(prompt(data, r["arm"]))
        or r["calls"]
        or not 0 < r["seconds"] <= r["elapsed"]
        or not 0 <= r["prep"] < r["elapsed"]
    ):
        raise ValueError("invalid packet or timing")
    p = sum(x for x, _ in r["steps"])
    c = sum(y for _, y in r["steps"])
    ok = exact(r["reply"], data)
    return r | dict(
        task_id=r["task"],
        rep=0,
        passed=ok,
        first_correct=ok,
        turns=len(r["steps"]),
        tool_calls=0,
        dep_reads=0,
        contexts=0,
        seconds=r["elapsed"],
        elapsed_seconds=r["elapsed"],
        prompt_tokens=p,
        cached_prompt_tokens=c,
        completion_tokens=r["output"],
        session_prompts=[r["steps"]],
        cached=c,
        uncached=p - c,
        tokens=p + r["output"],
    )


def totals(rows):
    fields = "passed turns tokens uncached cached output elapsed prep".split()
    return dict(n=len(rows), **{k: round(sum(r[k] for r in rows), 6) for k in fields})


def analyze(raw):
    tasks = {k: inspect_task(k) for k in sorted({p["task"] for p in schedule()})}
    rows = []
    for plan, line in zip(schedule(), raw.splitlines(), strict=True):
        r = load(line)
        if not plan.items() <= r.items():
            raise ValueError("plan")
        rows.append(score(r, tasks[r["task"]]))

    def table(group):
        return {a: totals([r for r in group if r["arm"] == a]) for a in ARMS}

    models = {m: table([r for r in rows if r["model"] == m]) for m in MODELS}
    buckets = {k: table([r for r in rows if r["task"].endswith(k)]) for k in ("once", "repeat")}
    comparisons = {a: compare(rows, "plain", a) for a in ARMS[1:]}
    eligible = [
        a
        for a in ARMS[1:]
        if not comparisons[a]["losses"]
        and all(t[a]["tokens"] < t["plain"]["tokens"] for t in models.values())
    ]
    total = table(rows)
    return dict(
        tasks=tasks,
        totals=total,
        models=models,
        buckets=buckets,
        comparisons=comparisons,
        preferred=min(eligible, key=lambda a: total[a]["tokens"], default="plain"),
        misses=[
            dict(
                task=r["task"],
                model=r["model"],
                arm=r["arm"],
                reply=r["reply"],
                expected=tasks[r["task"]]["expected"],
            )
            for r in rows
            if not r["passed"]
        ],
    )


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "trials.jsonl"
    print(json.dumps(analyze(path.read_text()), indent=2))
