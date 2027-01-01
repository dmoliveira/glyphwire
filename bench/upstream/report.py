"""Pair upstream outcomes by issue and model. No inference or generated code runs here."""

import json
from collections import Counter, defaultdict
from itertools import combinations
from math import isfinite
from random import Random

from glyphwire._json import load
from scripts.evaluate_efficiency import compare_results

from ..stats import percentile, saving
from .catalog import OUT, TASKS, read
from .patches import identity, inspect
from .study import ARMS, MODELS, question, schedule

METRICS = "passed valid changed ast regressions assertions turns tokens input cached uncached output generation validation seconds".split()
TESTS = read("preflight")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def score(plan, r, g, approved):
    key = plan["task"]
    require(plan.items() <= r.items() and plan.items() <= g.items(), "wrong pair")
    require(
        r["prompt"] == identity(question(key, r["arm"]))
        and g["reply_hash"] == identity(r["reply"]),
        "evidence drift",
    )
    require(type(r["calls"]) is int and r["calls"] == 0 and len(r["steps"]) >= 1, "calls")
    require(isfinite(r["elapsed"]) and 0 < r["seconds"] <= r["elapsed"] + 1e-6, "time")
    require(
        type(r["output"]) is int
        and r["output"] > 0
        and all(type(n) is type(c) is int and n >= c >= 0 for n, c in r["steps"]),
        "counters",
    )
    require(inspect(key, r["reply"]).items() <= g.items(), "patch drift")
    t = TESTS[key]
    require(
        t["before"] and not t["after"] and set(t["before"]) <= set(t["tests"]), "invalid reference"
    )
    valid = g["status"] == "valid"
    if valid:
        require(g["patch"] in approved and g["tests"] == len(t["tests"]), "unrecognized tests")
        require(
            type(g["failed"]) is list
            and set(g["failed"]) <= set(t["tests"])
            and len(g["failed"]) == len(set(g["failed"])),
            "test outcomes",
        )
        require(
            isfinite(g["seconds"]) and g["seconds"] > 0 and type(g["upstream_ast"]) is bool,
            "invalid test run",
        )
    else:
        require(
            g["failed"] is None and g["tests"] == 0 and g["seconds"] is None, "ungraded proposal"
        )
    used = sum(t for t, _ in r["steps"])
    cached = sum(c for _, c in r["steps"])
    duration = g["seconds"] or 0
    gen = r["elapsed"]
    return dict(
        **plan,
        repo=TASKS[key][0],
        task_id=key,
        passed=valid and not g["failed"],
        valid=valid,
        changed=question(key, r["arm"]) != question(key, "whole"),
        ast=g["upstream_ast"],
        status=g["status"],
        patch=g["patch"],
        regressions=len(set(g["failed"] or []) - set(t["before"])),
        assertions=g["tests"],
        turns=len(r["steps"]),
        tokens=used + r["output"],
        input=used,
        cached=cached,
        uncached=used - cached,
        output=r["output"],
        generation=gen,
        validation=duration,
        seconds=round(gen + duration, 6),
        session_prompts=[r["steps"]],
    )


def total(rows):
    values = {k: round(sum(r[k] for r in rows), 6) for k in METRICS}
    if values["valid"] != len(rows):
        values["validation"] = values["seconds"] = None
    return dict(
        n=len(rows),
        **values,
        **{f"p{n}": percentile([r["generation"] for r in rows], n / 100) for n in (50, 95, 99)},
    )


def totals(rows, arms=ARMS):
    return {a: total([r for r in rows if r["arm"] == a]) for a in arms}


def paired(rows, a, b):
    by = {(r["task"], r["model"], r["arm"]): r for r in rows}
    if len(by) != len(rows):
        raise ValueError("duplicates")
    return [(by[t, m, a], by[t, m, b]) for t, m in sorted({(r["task"], r["model"]) for r in rows})]


def compare(pairs):
    def metrics(r):
        return dict(
            task_id=r["task"] + "/" + r["model"],
            passed=r["passed"],
            turns=r["turns"],
            prompt_tokens=r["input"],
            cached_prompt_tokens=r["cached"],
            completion_tokens=r["output"],
            elapsed_seconds=r["generation"],
            tool_calls=0,
            session_prompts=r["session_prompts"],
        )

    a, b = [total([p[i] for p in pairs]) for i in (0, 1)]

    def flagged(fn):
        return [r["task"] + "/" + r["model"] for r, s in pairs if fn(r, s)]

    saved = {
        key: saving(a[key], b[key]) if a[key] and b[key] is not None else None
        for key in ("tokens", "input", "uncached", "output", "generation", "validation", "seconds")
    }
    return dict(
        n=len(pairs),
        saved=saved,
        losses=flagged(lambda r, s: r["passed"] and not s["passed"]),
        gains=flagged(lambda r, s: s["passed"] and not r["passed"]),
        extra_requests=flagged(lambda r, s: s["turns"] > r["turns"] and s["passed"] >= r["passed"]),
        token_wins=sum(s["tokens"] < r["tokens"] for r, s in pairs),
        generation_wins=sum(s["generation"] < r["generation"] for r, s in pairs),
        time_wins=sum(s["seconds"] < r["seconds"] for r, s in pairs if r["valid"] and s["valid"]),
        efficiency=compare_results(
            {
                side: [metrics(p[i]) for p in pairs]
                for i, side in enumerate(("baseline", "candidate"))
            },
            compact=True,
        ),
    )


def intervals(pairs, draws=100000):
    if not pairs:
        return {}
    groups = defaultdict(list)
    for r, s in pairs:
        groups[r["task"]].append((r, s))
    rng = Random(1919)
    keys = ["tokens", "generation"]
    if all(x["valid"] and y["valid"] for x, y in pairs):
        keys += ["seconds"]
    v = {
        k: [(sum(x[k] for x, y in p), sum(y[k] for x, y in p)) for p in groups.values()]
        for k in keys
    }
    samples = {k: [] for k in keys}
    for _ in range(draws):
        take = rng.choices(range(len(groups)), k=len(groups))
        for k in keys:
            a = v[k]
            samples[k].append(100 * (1 - sum(a[i][1] for i in take) / sum(a[i][0] for i in take)))
    return {
        k: [round(percentile(vals, q), 3) for q in (0.025, 0.975)] for k, vals in samples.items()
    }


def analyze(raw, grades):
    approved = set(read("reviewed"))
    rows = [
        score(p, load(r), load(g), approved)
        for p, r, g in zip(schedule(), raw.splitlines(), grades.splitlines(), strict=True)
    ]
    require({r["patch"] for r in rows if r["valid"]} == approved, "review mismatch")
    comparisons = {}
    for a, b in combinations(ARMS, 2):
        pairs = paired(rows, a, b)
        comp = compare(pairs)
        if (a, b) != ("whole", "both"):
            del comp["efficiency"]
        comparisons[a + "-" + b] = comp
    pairs = paired(rows, "whole", "both")
    matched = [(a, b) for a, b in pairs if a["passed"] and b["passed"]]
    primary = comparisons["whole-both"]
    report = compare(matched) if matched else None
    models = {model: totals([r for r in rows if r["model"] == model]) for model in MODELS}

    def grouped(metric):
        return {
            value: totals([r for r in rows if r[metric] == value])
            for value in sorted({r[metric] for r in rows})
        }

    projects = grouped("repo")
    exclusion = {
        k: compare([(x, y) for x, y in pairs if x["repo"] != k])["saved"] for k in projects
    }
    ci = intervals(pairs)
    same = ci if matched == pairs else intervals(matched)
    token_gate = (
        not primary["losses"]
        and not primary["extra_requests"]
        and all(
            arms["both"][k] < arms["whole"][k]
            for arms in models.values()
            for k in ("tokens", "uncached")
        )
    )
    speed_gate = bool(
        token_gate
        and same
        and same["seconds"][0] > 0
        and all(
            sum(a["seconds"] for a, b in matched if a["model"] == m)
            > sum(b["seconds"] for a, b in matched if a["model"] == m)
            for m in MODELS
        )
    )
    return dict(
        inputs=[identity(raw), identity(grades)],
        totals=totals(rows),
        models=models,
        issues=grouped("task"),
        projects=projects,
        comparisons=comparisons,
        same_success=report,
        intervals=ci,
        same_intervals=same,
        leave_one_project_out=exclusion,
        quality_and_tokens=token_gate,
        speed=speed_gate,
        distinct_patches=len(approved),
        status=dict(Counter(r["status"] for r in rows)),
        rows=rows,
    )


if __name__ == "__main__":
    print(
        json.dumps(
            analyze((OUT / "trials.jsonl").read_text(), (OUT / "grades.jsonl").read_text()),
            indent=2,
        )
    )
