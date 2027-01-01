"""Replay paired trials without losing site regressions inside imperfect batches."""

import json
import sys
from collections import Counter
from pathlib import Path

from glyphwire._json import load

from ..dispatch.report import compare
from .study import (
    ARMS,
    HEADERS,
    MODELS,
    OUT,
    batches,
    costs,
    decode,
    digest,
    evidence,
    render,
    schedule,
    select,
)

STATES = ("correct", "wrong", "abstain", "invalid")


def score(row, rows, truth):
    if row["arm"] == "letters":
        from .letters import parse, text_for

        layout, text = "flat", text_for(rows)
    else:
        layout, text = select(rows, row["arm"])
        parse = decode
    if (
        layout != row["layout"]
        or digest(text) != row["hash"]
        or row["calls"]
        or not row["steps"]
        or not 0 < row["seconds"] <= row["elapsed"]
        or not 0 <= row["prep"] < row["elapsed"]
        or row["prep"] + row["seconds"] > row["elapsed"] + 0.000002
    ):
        raise ValueError("observation drift")
    answers = parse(row["reply"], rows)
    states = (
        ["invalid"] * len(rows)
        if answers is None
        else [
            "abstain" if x is None else "correct" if x == y else "wrong"
            for x, y in zip(answers, truth, strict=True)
        ]
    )
    passed = all(k == "correct" for k in states)
    p = sum(x for x, _ in row["steps"])
    c = sum(y for _, y in row["steps"])
    return row | dict(
        task_id=row["task"],
        rep=0,
        passed=passed,
        first_correct=passed,
        turns=len(row["steps"]),
        seconds=row["elapsed"],
        elapsed_seconds=row["elapsed"],
        prompt_tokens=p,
        cached_prompt_tokens=c,
        completion_tokens=row["output"],
        session_prompts=[row["steps"]],
        tool_calls=0,
        dep_reads=0,
        contexts=0,
        cached=c,
        uncached=p - c,
        tokens=p + row["output"],
        states=states,
        answers=answers or [None] * len(rows),
        **{k: states.count(k) for k in STATES},
    )


def table(rows, arms=ARMS):
    result = {}
    for arm in arms:
        group = [r for r in rows if r["arm"] == arm]
        fields = (
            "passed",
            "turns",
            "tokens",
            "uncached",
            "cached",
            "output",
            "elapsed",
            "prep",
            *STATES,
        )
        metrics = {k: round(sum(r[k] for r in group), 6) for k in fields}
        answered = metrics["correct"] + metrics["wrong"]
        result[arm] = dict(
            **metrics,
            n=len(group),
            answered=answered,
            sites=sum(len(r["states"]) for r in group),
            precision=round(100 * metrics["correct"] / answered, 2) if answered else None,
        )
    return result


def analyze(raw):
    batch = batches()
    packets = [evidence(b) for b in batch]
    rows = []
    for p, line in zip(schedule(), raw.splitlines(), strict=True):
        r = load(line)
        if not p.items() <= r.items():
            raise ValueError("schedule")
        i = int(p["task"]) - 1
        rows.append(score(r, packets[i], [s["truth"] for _, s in batch[i]]))
    metrics = compare(rows, *ARMS)
    by_model = {m: table([r for r in rows if r["model"] == m]) for m in MODELS}
    transitions = Counter()
    exceptions = []
    for i in range(0, len(rows), 2):
        a, b = sorted(rows[i : i + 2], key=lambda r: ARMS.index(r["arm"]))
        for j, (x, y) in enumerate(zip(a["states"], b["states"], strict=True)):
            transitions[x + "-" + y] += 1
            rec = batch[int(a["task"]) - 1][j][1]
            if (x, y) != ("correct", "correct") or rec["fn"] == "unwrap_wrapped_function":
                exceptions.append(
                    dict(
                        model=a["model"],
                        batch=a["task"],
                        id=j + 1,
                        file=rec["file"],
                        line=rec["line"],
                        col=rec["col"],
                        expected=rec["truth"],
                        flat=a["answers"][j],
                        adaptive=b["answers"][j],
                        before=x,
                        after=y,
                    )
                )
    lost = sum(transitions["correct-" + s] for s in STATES if s != "correct")
    introduced = sum(transitions[s + "-wrong"] for s in STATES if s != "wrong")
    eligible = not (
        lost or introduced or metrics["extra_requests"] or any(r["invalid"] for r in rows)
    ) and all(v["adaptive"]["tokens"] < v["flat"]["tokens"] for v in by_model.values())
    speed = metrics["time_ci"][0] > 0 and all(
        v["adaptive"]["elapsed"] < v["flat"]["elapsed"] for v in by_model.values()
    )
    groups = [
        dict(
            layout=select(rs, "adaptive")[0],
            sites=len(rs),
            costs={k: costs(render(rs, k)) for k in HEADERS},
            totals=table([r for r in rows if int(r["task"]) == i]),
        )
        for i, rs in enumerate(packets, 1)
    ]
    return dict(
        eligible=eligible,
        speed=speed,
        totals=table(rows),
        models=by_model,
        comparison=metrics,
        lost=lost,
        introduced=introduced,
        transitions=transitions,
        exceptions=exceptions,
        batches=groups,
    )


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "trials.jsonl"
    print(json.dumps(analyze(path.read_text()), indent=2))
