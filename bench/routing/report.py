"""Recompute packet hashes, masked repairs and paired costs."""

import json
import sys
from collections import Counter
from functools import cache
from pathlib import Path

from glyphwire._json import load

from ..dispatch.report import compare
from .study import ARMS, MODELS, OUT, TASKS, Job, costs, options, sample, schedule


@cache
def fixture(task, arm):
    return Job(task, arm)


def replay(row):
    job = fixture(row["task"], row["arm"])
    attempts = row["attempts"]
    if not 1 <= len(attempts) <= 2 or any(
        a["calls"] or not a["steps"] or a["seconds"] <= 0 for a in attempts
    ):
        raise ValueError("attempts")
    checked = [job.finish(a["reply"]) for a in attempts]
    if len(attempts) != (1 if checked[0]["valid"] else 2) or not checked[-1].items() <= row.items():
        raise ValueError("replay")
    if not 0 <= row["prep"] < row["elapsed"] or row["elapsed"] + 0.000002 < row["prep"] + sum(
        a["seconds"] for a in attempts
    ):
        raise ValueError("timing")
    sessions = [a["steps"] for a in attempts]
    steps = [s for session in sessions for s in session]
    prompt = sum(x for x, _ in steps)
    cached = sum(y for _, y in steps)
    output = sum(a["output"] for a in attempts)
    return row | dict(
        task_id=row["task"],
        rep=0,
        first_correct=checked[0]["passed"],
        turns=len(steps),
        tool_calls=0,
        calls=0,
        dep_reads=0,
        contexts=0,
        seconds=row["elapsed"],
        elapsed_seconds=row["elapsed"],
        prompt_tokens=prompt,
        cached_prompt_tokens=cached,
        completion_tokens=output,
        session_prompts=sessions,
        cached=cached,
        uncached=prompt - cached,
        tokens=prompt + output,
        output=output,
        retries=len(attempts) - 1,
        sites=len(job.rows) - len(row["wrong"]),
    )


def table(rows):
    result = {}
    for arm in ARMS:
        group = [r for r in rows if r["arm"] == arm]
        keys = "passed first_correct sites local retries turns tokens uncached cached output elapsed prep".split()
        result[arm] = dict(
            n=len(group),
            layouts=Counter(r["layout"] for r in group),
            **{k: round(sum(r[k] for r in group), 6) for k in keys},
        )
    return result


def analyze(raw):
    rows = []
    for plan, line in zip(schedule(), raw.splitlines(), strict=True):
        r = load(line)
        if not plan.items() <= r.items():
            raise ValueError("schedule")
        rows.append(replay(r))
    groups = {m: table([r for r in rows if r["model"] == m]) for m in MODELS}
    comparisons = {}
    for base, candidate in [("plain", "local"), ("plain", "routed"), ("local", "routed")]:
        # The shared dispatch evaluator reserves "routed" for its own policy.
        pair = [
            r | {"arm": "left" if r["arm"] == base else "right"}
            for r in rows
            if r["arm"] in (base, candidate)
        ]
        c = compare(pair, "left", "right")
        c["criteria_met"] = (
            not c["losses"]
            and not c["extra_requests"]
            and all(
                t[candidate][k] < t[base][k] for t in groups.values() for k in ("tokens", "elapsed")
            )
        )
        comparisons[base + "-" + candidate] = c
    tasks = {}
    for task in TASKS:
        job = fixture(task, "routed")
        tasks[task] = dict(
            locations=sample(task)[0],
            layout=job.layout,
            local=len(job.fixed),
            estimates={k: costs(v) for k, v in options(job.pending)},
            totals=table([r for r in rows if r["task"] == task]),
        )
    return dict(
        totals=table(rows),
        models=groups,
        tasks=tasks,
        comparisons=comparisons,
        misses=[
            {k: r[k] for k in ("task", "model", "arm", "wrong", "valid")}
            for r in rows
            if not r["passed"]
        ],
    )


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "trials.jsonl"
    print(json.dumps(analyze(path.read_text()), indent=2))
