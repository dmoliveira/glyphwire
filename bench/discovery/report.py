"""Replay model-visible prompts and score withheld labels independently."""

import ast
import json
import sys
from collections import Counter
from pathlib import Path

from glyphwire._json import dump, load

from ..dispatch.report import compare
from .scan import OUT
from .study import ARMS, INSTRUCTION, MODELS, RAW, batches, decode, digest, pack, plan


def score(r):
    batch = batches()[int(r["task"]) - 1]
    expected = [site["truth"] for _, site in batch]
    attempts = r["attempts"]
    if len(attempts) not in (1, 2):
        raise ValueError("attempt count")
    predictions = None
    for i, a in enumerate(attempts):
        if r["arm"] == "context":
            from .context import enriched
            from .context import prompt as context_prompt

            if len(attempts) != 1:
                raise ValueError("follow-up trial count")
            rows, indices = enriched(batch)
            text = context_prompt(rows)
        else:
            rows, indices = pack(batch, "all" if i else r["arm"])
            text = INSTRUCTION + dump(rows)
        if i:
            text += "\nRetry. Check the exact number of rows and allowed names."
        if (
            predictions is not None
            or digest(text) != a["hash"]
            or not a["steps"]
            or a["calls"]
            or a["seconds"] <= 0
        ):
            raise ValueError("invalid attempt")
        answers = decode(a["reply"], rows)
        if answers is not None:
            predictions = [answers[j] for j in indices]
    if predictions is None and len(attempts) == 1 and r["arm"] != "context":
        raise ValueError("missing retry")
    if r["elapsed"] + 0.000002 < sum(a["seconds"] for a in attempts):
        raise ValueError("timing")
    sessions = [a["steps"] for a in attempts]
    steps = sum(sessions, [])
    prompt = sum(x for x, _ in steps)
    cached = sum(y for _, y in steps)
    output = sum(a["output"] for a in attempts)
    wrong = [i for i, v in enumerate(expected) if predictions is None or predictions[i] != v]
    return r | dict(
        task_id=r["task"],
        rep=0,
        passed=not wrong,
        first_correct=not wrong and len(attempts) == 1,
        turns=len(steps),
        tool_calls=0,
        calls=0,
        dep_reads=0,
        contexts=0,
        seconds=r["elapsed"],
        elapsed_seconds=r["elapsed"],
        prompt_tokens=prompt,
        cached_prompt_tokens=cached,
        completion_tokens=output,
        session_prompts=sessions,
        cached=cached,
        uncached=prompt - cached,
        tokens=prompt + output,
        output=output,
        retries=len(attempts) - 1,
        correct=len(batch) - len(wrong),
        sites=len(batch),
        wrong=wrong,
        predictions=predictions or [None] * len(batch),
    )


def table(rows, arms=ARMS):
    keys = "passed first_correct sites correct turns tokens output uncached cached elapsed retries".split()
    return {
        arm: {k: round(sum(r[k] for r in rows if r["arm"] == arm), 6) for k in keys} for arm in arms
    }


def spelling(records, attributes):
    proposed = wrong = 0
    for r in records:
        try:
            expr = ast.parse(r["value"], mode="eval").body
        except SyntaxError:
            continue
        value = (
            expr.id
            if isinstance(expr, ast.Name)
            else expr.attr
            if attributes and isinstance(expr, ast.Attribute)
            else None
        )
        if value in r["choices"]:
            proposed += 1
            wrong += int(value != r["truth"])
    return dict(n=len(records), proposed=proposed, wrong=wrong, abstain=len(records) - proposed)


def analyze(raw):
    rows = []
    for p, line in zip(plan(), raw.splitlines(), strict=True):
        r = load(line)
        if not p.items() <= r.items():
            raise ValueError("schedule drift")
        rows.append(score(r))
    match = compare(rows, "all", "reuse")
    totals = table(rows)
    models = {m: table([r for r in rows if r["model"] == m]) for m in MODELS}
    details = []
    losses = gains = conflicts = 0
    ceiling = 0
    for i, b in enumerate(batches(), 1):
        unique, ids = pack(b, "reuse")
        for j in range(len(unique)):
            labels = Counter(site["truth"] for k, (_, site) in enumerate(b) if ids[k] == j)
            conflicts += int(len(labels) > 1)
            ceiling += max(labels.values())
        group = [r for r in rows if int(r["task"]) == i]
        for m in MODELS:
            w = {r["arm"]: set(r["wrong"]) for r in group if r["model"] == m}
            losses += len(w["reuse"] - w["all"])
            gains += len(w["all"] - w["reuse"])
        details.append(dict(n=len(b), unique=len(unique), results=table(group)))
    data = json.loads(RAW.read_text())
    records = [r for d in data.values() for r in d["records"] if len(r["choices"]) > 1]
    return dict(
        totals=totals,
        models=models,
        comparison=match,
        losses=losses,
        gains=gains,
        conflicts=conflicts,
        ceiling=ceiling,
        batches=details,
        packages={k: v["counts"] for k, v in data.items()},
        scan=sum((Counter(d["counts"]) for d in data.values()), Counter()),
        names=spelling(records, False),
        attributes=spelling(records, True),
        errors=[
            dict(model=r["model"], arm=r["arm"], batch=r["task"], indices=r["wrong"])
            for r in rows
            if r["wrong"]
        ],
    )


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "trials.jsonl"
    print(json.dumps(analyze(path.read_text()), indent=2))
