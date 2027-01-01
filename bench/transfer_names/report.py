"""Replay model calls, keep each site once and isolate the synthetic stress cases."""

import json
import sys
from hashlib import sha256
from pathlib import Path

from glyphwire._json import load

from ..dispatch.report import compare
from ..stats import interval, saving
from ..verification.agreement import agree
from ..verification.report import read_call, score, table
from ..verification.residual import route
from .prepare import OUT
from .study import MODELS, PATHS, SAMPLE, plans, stress

GROUPS = ("agreement", *MODELS)


def restore(labels, answers):
    if labels.count(None) != len(answers):
        raise ValueError("wrong number of predictions")
    it = iter(answers)
    return [a if a is not None else next(it) for a in labels]


def paired(answers):
    return dict(agreement=agree(*(answers[m] for m in MODELS)), **answers)


def challenge(answers):
    rows = stress()
    policies = paired(answers) | {"local": route(rows)[0]}
    result = {}
    for key, v in policies.items():
        correct = sum(a in s[4] for a, s in zip(v, rows, strict=True))
        result[key] = dict(
            correct=correct,
            wrong=len(rows) * 2 - correct - 2 * v.count(None),
            review=2 * v.count(None),
            answers=v,
        )
    return result


def summarize(records):
    result = table(records, PATHS)
    for metrics in result.values():
        del metrics["lost"], metrics["caught"]
    return result


def matched(rs, totals):
    if all(r["turns"] for r in rs):
        return compare(rs, *PATHS)
    # The shared evaluator requires positive turns. Keep zero-call pairs intact.
    pairs = list(zip(rs[::2], rs[1::2], strict=True))
    left, right = totals.values()
    return dict(
        saved={k: saving(left[k], right[k]) for k in ("tokens", "uncached", "turns", "seconds")},
        time_ci=interval(pairs),
        faster=sum(a["seconds"] > b["seconds"] for a, b in pairs),
        extra_requests=[
            b["task"] for a, b in pairs if b["turns"] > a["turns"] and b["passed"] >= a["passed"]
        ],
        efficiency=None,
    )


def analyze(sample, raw):
    tasks = sample["tasks"]
    calls = list(map(load, raw.splitlines()))
    it = iter(calls)
    records = []
    sites = []
    for task, labels, rest, _, schedule in plans(tasks):
        observed = {}
        times = []
        for p, packet in schedule:
            r = next(it, None)
            if r is None or not p.items() <= r.items() or not 0 <= r["routing"] < float("inf"):
                raise ValueError("schedule drift")
            times.append(r["routing"])
            observed[p["path"], p["model"]] = (r["call"], read_call(r["call"], packet))
        if task == "stress":
            counterexamples = challenge({m: observed["full", m][1] for m in MODELS})
            continue
        rows = tasks[task]["rows"]
        truth = tasks[task]["truth"]
        results = {}
        for path in PATHS:
            local = path == "local"
            shared = local and len(rest) == len(rows)
            used = {}
            answers = {}
            for m in MODELS:
                if local and not rest:
                    used[m] = []
                    answers[m] = labels
                else:
                    call, pred = observed["full" if shared else path, m]
                    used[m] = [call]
                    answers[m] = restore(labels, pred) if local else pred
            results[path] = paired(answers)
            for group, v in results[path].items():
                needed = sum(used.values(), []) if group == "agreement" else used[group]
                r = score(
                    dict(task=task, model=group, routing=times[0]),
                    "name_first" if local else "full",
                    v,
                    needed,
                    truth,
                )
                records.append(r | dict(arm=path))
        for i, (row, t) in enumerate(zip(rows, truth, strict=True)):
            sites.append(
                dict(
                    task=task,
                    file=row[1],
                    line=row[5],
                    id=row[0],
                    expected=t,
                    match=labels[i],
                    **{k: {m: v[i] for m, v in g.items()} for k, g in results.items()},
                )
            )
    if next(it, None) is not None:
        raise ValueError("extra observations")
    groups = {}
    for m in GROUPS:
        rs = [r for r in records if r["model"] == m]
        totals = summarize(rs)
        groups[m] = dict(
            totals=totals,
            comparison=matched(rs, totals),
            losses=sum(s["full"][m] == s["expected"] != s["local"][m] for s in sites),
            gains=sum(s["local"][m] == s["expected"] != s["full"][m] for s in sites),
            batches={t: summarize([r for r in rs if r["task"] == t]) for t in tasks},
        )
    a = groups["agreement"]
    x, y = a["totals"].values()
    passed = (
        5 * y["tokens"] <= 4 * x["tokens"]
        and not (y["wrong"] or a["losses"])
        and all(b["local"]["turns"] <= b["full"]["turns"] for b in a["batches"].values())
    )
    return dict(
        natural_pass=passed,
        speed=(a["comparison"]["time_ci"] or [0])[0] > 0,
        counts=sample["counts"],
        physical=dict(
            requests=len(calls),
            tokens=sum(r["call"]["steps"][0][0] + r["call"]["output"] for r in calls),
        ),
        groups=groups,
        stress=counterexamples,
        sites=sites,
    )


if __name__ == "__main__":
    source = SAMPLE.read_bytes()
    if sha256(source).hexdigest() != (OUT / "sample.sha256").read_text().strip():
        raise ValueError("sample drift")
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "trials.jsonl"
    print(json.dumps(analyze(load(source.decode()), path.read_text()), indent=2))
