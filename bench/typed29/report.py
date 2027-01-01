"""Verify frozen request bindings, exact locations and cumulative retry costs."""

import ast
import math

from ..shape24.report import compare, total
from . import labels
from .fixtures import OUT, sites
from .study import (
    DEV,
    MODELS,
    TASKS,
    candidates,
    dump,
    identity,
    jobs,
    question,
    require,
    resolve,
    rows,
)

ARMS = (*DEV, *labels.FORMATS)


def instrument(t, site):
    """Wrap the exact selected expression in memory. Never execute it."""
    lines = t["source"].encode().splitlines(keepends=True)
    nodes = sites(ast.parse(t["source"]).body[0])
    node = nodes[candidates(t).index(site)]
    start = sum(map(len, lines[: node.lineno - 1])) + node.col_offset
    end = sum(map(len, lines[: node.end_lineno - 1])) + node.end_col_offset
    raw = t["source"].encode()
    text = (raw[:start] + b"trace(" + raw[start:end] + b")" + raw[end:]).decode()
    ast.parse(text)
    return text


def group(t, target):
    if len(resolve(t, "name", dump(target["name"]))) == 1:
        return "unique"
    if len(resolve(t, "typed", dump([target["name"], target["kind"]]))) == 1:
        return "type"
    return "repeated"


def verify_step(r):
    require(type(r["reply"]) is str and r["calls"] == 0 and len(r["steps"]) == 1, "turn")
    a, b = r["steps"][0]
    require(
        type(a) is type(b) is int
        and a > 0
        and 0 <= b <= a
        and type(r["output"]) is int
        and r["output"] > 0,
        "usage",
    )
    require(math.isfinite(r["seconds"]) and r["seconds"] > 0, "time")


def score(meta, r):
    require(meta.items() <= r.items(), "binding")
    t = TASKS[r["task"]]
    arm = r["arm"]
    (target,) = [v for v in candidates(t) if v["line"] == t["target"]]
    verify_step(r)
    main = arm in DEV
    hits = (resolve if main else labels.select)(t, arm, r["reply"])
    q = question(t, hits) if main else None
    require(("continuation" in r) == ("retry_binding" in r) == bool(q), "retry policy")
    first = len(hits) == 1 and hits[0] == target
    first_tokens = r["steps"][0][0] + r["output"]
    parts = [r]
    if q:
        require(r["retry_binding"] == identity(q), "retry prompt")
        v = r["continuation"]
        verify_step(v)
        require("continuation" not in v, "second retry")
        parts.append(v)
        hits = resolve(t, "line", v["reply"], hits)
    status = "missing" if not hits else "ambiguous" if len(hits) > 1 else "wrong"
    if len(hits) == 1 and instrument(t, hits[0]) == instrument(t, target):
        status = "correct"
    return r | dict(
        status=status,
        passed=status == "correct",
        first=first,
        first_tokens=first_tokens,
        group=group(t, target),
        retry=bool(q),
        clarification=q,
        steps=[v["steps"][0] for v in parts],
        output=sum(v["output"] for v in parts),
        seconds=sum(v["seconds"] for v in parts),
    )


def records(root=OUT):
    for base, schedule in ((root, jobs), (root / "labels", labels.jobs)):
        for m in range(2):
            for (meta, _), r in zip(schedule(m), rows(base, m), strict=True):
                yield score(meta, r)


def stats(group):
    d = total(group)
    del d["reserved_only"]
    d["first_correct"] = sum(r["first"] for r in group)
    d["first_tokens"] = sum(r["first_tokens"] for r in group)
    d["retry_tokens"] = d["tokens"] - d["first_tokens"]
    d["retries"] = sum(r["retry"] for r in group)
    d["recovered"] = sum(r["retry"] and r["passed"] for r in group)
    d["uncached"] = d["tokens"] - d["cached_prompt_tokens"]
    return d


def analyze(root=OUT):
    data = list(records(root))
    by = {a: [v for v in data if v["arm"] == a] for a in ARMS}
    require(all(len(group) == len(MODELS) * len(TASKS) for group in by.values()), "count")
    results = {}
    for arm, group in by.items():
        results[arm] = stats(group) | dict(
            models={m: stats([r for r in group if r["model"] == m]) for m in MODELS},
            buckets={
                g: stats([r for r in group if r["group"] == g])
                for g in ("unique", "type", "repeated")
            },
            misses=[r["task"] + "/" + r["model"] for r in group if not r["passed"]],
        )
    pairs = {}
    for a, b in [("line", arm) for arm in ARMS[1:]] + [("name", "typed"), ("sparse", "id")]:
        pairs[a + "/" + b] = compare(by[a], by[b])
    return dict(results=results, pairs=pairs)
