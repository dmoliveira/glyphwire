"""Deterministic live replay. Host transport and measured CLI usage stay separate."""

import json
import sys
from pathlib import Path

from glyphwire._json import load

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


def score(r, p, page, provider=provide):
    if (
        not p.items() <= r.items()
        or r["calls"] != len(r["trace"])
        or not 0 < r["seconds"] <= r["elapsed"]
        or not r["steps"]
        or type(r["output"]) is not int
        or r["output"] < 1
    ):
        raise ValueError("observation drift")
    text, frames = provider(page, p["arm"])
    digest = fingerprint(page, p["target"], p["arm"], text, frames)
    for event in r["trace"]:
        if (
            event["hash"] != digest
            or event["frames"] != len(frames)
            or not 0 <= event["seconds"] <= r["elapsed"]
        ):
            raise ValueError("tool drift")
    answer = decode(r["reply"], len(page.ids))
    truth = page.answer(p["target"])
    passed = r["calls"] == 1 and answer == truth
    mapped = [page.ids[i - 1] for i in (answer or [])]
    source = [jid for jid, state in zip(page.ids, page.labels, strict=True) if state == p["target"]]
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


def analyze(raw):
    records = []
    errors = []
    for (p, page), line in zip(schedule(), raw.splitlines(), strict=True):
        obs = load(line)
        record = score(obs, p, page)
        if not record["passed"]:
            errors.append(
                dict(
                    **p,
                    repo=page.repo,
                    expected=page.answer(p["target"]),
                    reply=obs["reply"],
                    calls=obs["calls"],
                )
            )
        records.append(record)
    comparison = {
        a + "-" + b: contrast(records, a, b)
        for a, b in (("pairs", "groups"), ("pairs", "default"), ("groups", "default"))
    }
    return dict(
        totals=summarize(records, ARMS),
        models={m: summarize([r for r in records if r["model"] == m], ARMS) for m in MODELS},
        comparisons=comparison,
        errors=errors,
        tasks={
            p.key: dict(
                repo=p.repo,
                size=len(p.ids),
                expected=p.answer(t),
                target=t,
                totals=summarize([r for r in records if r["task"] == p.key], ARMS),
            )
            for p, t in tasks()
        },
    )


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "trials.jsonl"
    print(json.dumps(analyze(path.read_text()), indent=2))
