"""Evaluate the frozen policy, reusing the same observation for an unchanged arm."""

import json
import sys
from hashlib import sha256
from pathlib import Path

from glyphwire._json import load
from scripts.evaluate_efficiency import compare_results

from ..focused.report import replay
from ..stats import interval, saving
from .study import ARMS, MODELS, POLICY, project, schedule

OUT = Path("results/dispatch")
POLICIES = (*ARMS, "routed")
COUNTERS = "first_correct passed turns calls dep_reads contexts tokens cached uncached output seconds".split()


def select(rows, policy):
    return [r for r in rows if r["arm"] == (POLICY[r["model"]] if policy == "routed" else policy)]


def totals(rows):
    return {"n": len(rows), **{k: round(sum(r[k] for r in rows), 6) for k in COUNTERS}}


def identity(r):
    return f"{r['model']}/{r['task']}/{r['rep'] + 1}"


def compare(rows, base, candidate):
    a, b = [{identity(r): r for r in select(rows, p)} for p in (base, candidate)]
    if a.keys() != b.keys():
        raise ValueError("incomplete pairs")
    matched = [(a[k], b[k]) for k in sorted(a)]
    left, right = totals(a.values()), totals(b.values())
    fields = "passed turns prompt_tokens cached_prompt_tokens completion_tokens elapsed_seconds tool_calls session_prompts".split()

    def metrics(side):
        return [dict(task_id=k, **{f: r[f] for f in fields}) for k, r in side.items()]

    scores = compare_results(dict(baseline=metrics(a), candidate=metrics(b)), compact=True)
    extra = [
        identity(y) for x, y in matched if y["turns"] > x["turns"] and y["passed"] >= x["passed"]
    ]
    losses = [
        identity(y)
        for x, y in matched
        if any(x[f] and not y[f] for f in ("first_correct", "passed"))
    ]
    deltas = {k: saving(left[k], right[k]) for k in ("tokens", "uncached", "turns", "seconds")}
    return dict(
        saved=deltas,
        extra_requests=extra,
        losses=losses,
        time_ci=interval(matched),
        changed=sum(x["arm"] != y["arm"] for x, y in matched),
        faster=sum(x["seconds"] > y["seconds"] for x, y in matched),
        efficiency=scores,
    )


def analyze(raw):
    rows = []
    for line, plan in zip(raw.splitlines(), schedule(), strict=True):
        r = load(line.decode())
        if not plan.items() <= r.items() or r["seconds"] <= 0:
            raise ValueError("schedule")
        rows.append(replay(r, project) | dict(rep=plan["rep"]))
    groups = {}
    for key, group in (
        ("combined", rows),
        ("first", [r for r in rows if not r["rep"]]),
        ("second", [r for r in rows if r["rep"]]),
    ):
        groups[key] = dict(
            totals={p: totals(select(group, p)) for p in POLICIES},
            vs={p: compare(group, p, "routed") for p in ARMS},
        )
    models = {}
    for m in MODELS:
        group = [r for r in rows if r["model"] == m]
        models[m] = dict(
            totals={p: totals(select(group, p)) for p in ARMS}, keys_vs_auto=compare(group, *ARMS)
        )
    gate = all(
        not v["extra_requests"]
        and not v["losses"]
        and all(v["saved"][k] > 0 for k in ("tokens", "uncached", "seconds"))
        for key in ("first", "second")
        for v in groups[key]["vs"].values()
    ) and all(v["time_ci"][0] > 0 for v in groups["combined"]["vs"].values())
    fields = ["model", "task", "arm", "rep", "pos", *COUNTERS]
    return dict(
        sha256=sha256(raw).hexdigest(),
        policy=POLICY,
        gate=gate,
        groups=groups,
        models=models,
        trials=[
            {k: r[k] for k in fields} | dict(actions=[a["tool"] for a in r["actions"]])
            for r in rows
        ],
    )


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "trials.jsonl"
    print(json.dumps(analyze(path.read_bytes()), indent=2))
