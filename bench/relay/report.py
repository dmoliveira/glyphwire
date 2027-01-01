"""Deterministic live replay. Host transport and measured CLI usage stay separate."""

import argparse
import json
from itertools import combinations
from pathlib import Path

from glyphwire._json import dump, load

from ..dispatch.report import compare
from ..stats import percentile
from .data import OUT, tasks
from .study import ARMS, MODELS, fingerprint, provide, schedule


def decode(text, size):
    try:
        answer = load(text)
    except (TypeError, ValueError):
        return None
    if (
        type(answer) is not list
        or any(type(i) is not int or not 1 <= i <= size for i in answer)
        or sorted(set(answer)) != answer
    ):
        return None
    return answer


def score(r, p, page, variant=None):
    if (
        not p.items() <= r.items()
        or type(r["calls"]) is not int
        or len(r["steps"]) < 1 + r["calls"]
        or any(type(s) is not int or type(c) is not int or not 0 <= c <= s for s, c in r["steps"])
        or r["calls"] != len(r["trace"])
        or not 0 < r["seconds"] <= r["elapsed"]
        or not r["steps"]
        or type(r["output"]) is not int
        or r["output"] < 1
    ):
        raise ValueError("observation drift")
    provider = variant.provide if variant else provide
    sign = variant.fingerprint if variant else fingerprint
    text, frames = provider(page, p["arm"])
    digest = sign(page, p["target"], p["arm"], text, frames)
    for event in r["trace"]:
        if (
            event["hash"] != digest
            or event["frames"] != len(frames)
            or not 0 <= event["seconds"] <= r["elapsed"]
        ):
            raise ValueError("tool drift")
    if variant and hasattr(variant, "resolve"):
        answer = variant.resolve(page, p["arm"], r["reply"])
        if dump(r["answer"]) != dump(answer):
            raise ValueError("answer mapping drift")
        truth = variant.oracle(page, p["target"])
    else:
        answer = decode(r["reply"], len(page.ids))
        truth = page.answer(p["target"])
    passed = r["calls"] == 1 and answer == truth
    mapped = [page.ids[i - 1] for i in (answer or [])]
    source = [page.ids[i - 1] for i in truth]
    if passed and mapped != source:
        raise ValueError("ID drift")
    prompt = sum(s for s, _ in r["steps"])
    cached = sum(c for _, c in r["steps"])
    return dict(
        **p,
        task_id=p["task"],
        rep=p.get("round", 0),
        first_correct=passed,
        passed=passed,
        invalid=answer is None,
        tool_violation=r["calls"] != 1,
        omitted=len(set(truth) - set(answer or [])),
        extra=len(set(answer or []) - set(truth)),
        target_count=len(truth),
        turns=len(r["steps"]),
        calls=r["calls"],
        tool_calls=r["calls"],
        dep_reads=0,
        contexts=0,
        frames=len(frames) * r["calls"],
        wire_bytes=sum(len(f.encode()) for f in frames) * r["calls"],
        tool_ms=1000 * sum(t["seconds"] for t in r["trace"]),
        seconds=r["elapsed"],
        elapsed_seconds=r["elapsed"],
        tokens=prompt + r["output"],
        uncached=prompt - cached,
        cached=cached,
        output=r["output"],
        prompt_tokens=prompt,
        cached_prompt_tokens=cached,
        completion_tokens=r["output"],
        session_prompts=[r["steps"]],
    )


def totals(rows):
    fields = "passed invalid tool_violation target_count omitted extra turns calls frames wire_bytes tool_ms seconds tokens prompt_tokens cached uncached output".split()
    if all("target_count" not in r for r in rows):
        fields = [k for k in fields if k not in ("extra", "omitted", "target_count")]
    counts = {k: round(sum(r[k] for r in rows), 6) for k in fields}
    return dict(
        n=len(rows),
        **counts,
        **{
            f"p{q}": round(percentile([r["seconds"] for r in rows], q / 100), 4)
            for q in (50, 95, 99)
        },
    )


def summarize(rows, arms):
    return {a: totals([r for r in rows if r["arm"] == a]) for a in arms}


def contrast(rows, a, b):
    v = compare(rows, a, b)
    groups = {m: summarize([r for r in rows if r["model"] == m], (a, b)) for m in MODELS}
    return dict(
        **v,
        passes=not (v["losses"] or v["extra_requests"])
        and all(g[b]["tokens"] < g[a]["tokens"] for g in groups.values()),
        speed=bool(
            v["time_ci"]
            and v["time_ci"][0] > 0
            and all(g[b]["seconds"] < g[a]["seconds"] for g in groups.values())
        ),
    )


def analyze(raw, variant=None):
    if variant:
        plans = variant.schedule()
        cases = variant.cases()
        expected = variant.oracle
        arms = variant.ARMS
    else:
        plans = schedule()
        cases = tasks()

        def expected(p, t):
            return p.answer(t)

        arms = ARMS
    records = []
    errors = []
    for (p, page), line in zip(plans, raw.splitlines(), strict=True):
        obs = load(line)
        record = score(obs, p, page, variant)
        if not record["passed"]:
            errors.append(
                dict(
                    **p,
                    repo=page.repo,
                    expected=expected(page, p["target"]),
                    reply=obs["reply"],
                    calls=obs["calls"],
                )
            )
        records.append(record)
    comparison = {a + "-" + b: contrast(records, a, b) for a, b in combinations(arms, 2)}
    return dict(
        totals=summarize(records, arms),
        models={m: summarize([r for r in records if r["model"] == m], arms) for m in MODELS},
        comparisons=comparison,
        errors=errors,
        tasks={
            p.key: dict(
                repo=p.repo,
                size=len(p.ids),
                expected=expected(p, t),
                target=t,
                totals=summarize([r for r in records if r["task"] == p.key], arms),
            )
            for p, t in cases
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--references", action="store_true")
    flags.add_argument("--fresh", action="store_true")
    args = parser.parse_args()
    from . import references, transfer

    variant = references if args.references else transfer if args.fresh else None
    filename = "references" if args.references else "replication" if args.fresh else "trials"
    path = args.path or OUT / (filename + ".jsonl")
    print(json.dumps(analyze(path.read_text(), variant), indent=2))
