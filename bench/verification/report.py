"""Audit the recorded schedule and reconstruct the cost of each verification policy."""

import json
import sys
from pathlib import Path

from glyphwire._json import load

from ..dispatch.report import compare
from .study import ARMS, MODELS, OUT, cases, decode, digest, evidence, flagged, render, schedule


def read_call(call, rows):
    if (
        call["hash"] != digest(render(rows, "flat"))
        or call["calls"]
        or not 0 < call["seconds"] <= call["elapsed"]
        or len(call["steps"]) != 1
        or not 0 <= call["steps"][0][1] <= call["steps"][0][0]
        or call["output"] < 0
    ):
        raise ValueError("call drift")
    answers = decode(call["reply"], rows)
    return answers or [None] * len(rows)


def policies(r, other, rows):
    first = r["first"]
    answers = read_call(first, rows)
    second = read_call(other, rows)
    subset = flagged(rows, answers)
    ids = [s[0] for s in subset]
    if (
        ids != r["ids"]
        or not 0 <= r["routing"] < float("inf")
        or (r["check"] is not None) != (0 < len(ids) < len(rows))
    ):
        raise ValueError("route drift")
    check = r["check"] if r["check"] is not None else other
    checked = read_call(check, subset) if r["check"] is not None else second if ids else []
    votes = dict(zip(ids, checked, strict=True))
    direct = [a if s[0] not in votes else None for s, a in zip(rows, answers, strict=True)]
    selective = [a if votes.get(s[0], a) == a else None for s, a in zip(rows, answers, strict=True)]
    full = [a if a == b else None for a, b in zip(answers, second, strict=True)]
    return dict(
        single=(answers, [first]),
        defer=(direct, [first]),
        selective=(selective, [first, check] if ids else [first]),
        full=(full, [first, other]),
    )


def score(r, arm, answers, used, truth):
    correct = sum(a == t for a, t in zip(answers, truth, strict=True))
    review = answers.count(None)
    passed = correct == len(truth)
    elapsed = sum(c["elapsed"] for c in used) + (
        r["routing"] if arm in ("defer", "selective", "name_first") else 0
    )
    p = sum(c["steps"][0][0] for c in used)
    cached = sum(c["steps"][0][1] for c in used)
    output = sum(c["output"] for c in used)
    return dict(
        task_id=r["task"],
        task=r["task"],
        model=r["model"],
        rep=0,
        arm=arm,
        correct=correct,
        wrong=len(truth) - correct - review,
        review=review,
        passed=passed,
        first_correct=passed,
        turns=len(used),
        seconds=elapsed,
        elapsed_seconds=elapsed,
        prompt_tokens=p,
        cached_prompt_tokens=cached,
        completion_tokens=output,
        session_prompts=[c["steps"] for c in used],
        tool_calls=0,
        calls=0,
        dep_reads=0,
        contexts=0,
        cached=cached,
        uncached=p - cached,
        tokens=p + output,
        output=output,
    )


def table(rows, arms=ARMS):
    totals = {}
    for arm in arms:
        group = [r for r in rows if r["arm"] == arm]
        m = {
            k: round(sum(r[k] for r in group), 6)
            for k in "correct wrong review passed turns seconds cached uncached output tokens".split()
        }
        baseline = totals.get(arms[0], m)
        n = m["correct"] + m["wrong"]
        totals[arm] = dict(
            **m,
            caught=baseline["wrong"] - m["wrong"],
            lost=baseline["correct"] - m["correct"],
            precision=round(100 * m["correct"] / n, 2) if n else None,
        )
    return totals


def analyze(raw):
    inputs = {k: evidence(v) for k, v in cases().items()}
    records = {}
    for p, line in zip(schedule(), raw.splitlines(), strict=True):
        r = load(line)
        if not p.items() <= r.items():
            raise ValueError("schedule")
        records[r["task"], r["model"]] = r
    rows = []
    exceptions = []
    actual = []
    for (task, model), r in records.items():
        other = records[task, MODELS[1 - MODELS.index(model)]]["first"]
        truth = [s["truth"] for _, s in cases()[task]]
        variants = policies(r, other, inputs[task])
        actual.extend(c for c in (r["first"], r["check"]) if c)
        for arm, (answers, used) in variants.items():
            rows.append(score(r, arm, answers, used, truth))
        for i, (s, t) in enumerate(zip(inputs[task], truth, strict=True)):
            labels = {a: v[0][i] for a, v in variants.items()}
            if any(labels[a] != t for a in ("single", "selective", "full")):
                exceptions.append(
                    dict(
                        task=task,
                        model=model,
                        id=s[0],
                        file=s[1],
                        line=s[5],
                        value=s[7],
                        expected=t,
                        flagged=s[0] in r["ids"],
                        **labels,
                    )
                )
    totals = table(rows)
    models = {m: table([r for r in rows if r["model"] == m]) for m in MODELS}
    batches = {t: table([r for r in rows if r["task"] == t]) for t in inputs}
    groups = {
        label: table([r for r in rows if r["task"].startswith("repeat-") == repeat])
        for label, repeat in (("Repeated", True), ("New", False))
    }
    comparisons = {a: compare(rows, a, "selective") for a in ("single", "full")}
    eligible = (
        not totals["selective"]["wrong"]
        and all(g["selective"]["correct"] >= g["full"]["correct"] for g in groups.values())
        and 5 * totals["selective"]["tokens"] <= 4 * totals["full"]["tokens"]
    )
    speed = comparisons["full"]["time_ci"][0] > 0 and all(
        g["selective"]["seconds"] < g["full"]["seconds"] for g in models.values()
    )
    return dict(
        eligible=eligible,
        speed=speed,
        physical=dict(
            requests=len(actual), tokens=sum(c["steps"][0][0] + c["output"] for c in actual)
        ),
        flagged=sum(len(r["ids"]) for r in records.values()),
        totals=totals,
        models=models,
        groups=groups,
        batches=batches,
        comparisons=comparisons,
        exceptions=exceptions,
    )


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "trials.jsonl"
    print(json.dumps(analyze(path.read_text()), indent=2))
