"""Paired local generation of a tool and filter, with a separately charged retry."""

import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

from bench.eligible.study import MODELS
from bench.local import Local
from bench.repeated.study import model
from glyphwire._json import dump

from .dispatch import HOLD, deliver, issue, request
from .tasks import expected, schedule

ROOT = Path("results/typed")
RUNS = Path("runs/typed")
HASHES = {
    "coder": "a26b16a8a77b7ef30d9220c76f35f8c602712243518f33fe7dc74ef8a91d23da",
    "smol": "bf79ffa69019516fcefd4a2797a13f084a22da8f63b4a7cab03d57f988b779d7",
}


def label(value):
    return value if value in (None, HOLD) else value.text(False)


def trial(rep, pos, arm, task, call, elapsed=None):
    key, row, text, target = task
    start = perf_counter()
    permission = issue(row, text)
    allowed, binding = permission
    trace = []

    def propose(short):
        messages, grammar, choices = request(text, short)
        raw = call(messages, grammar)
        choice = choices.get(raw["value"]) if raw["stop"] is True else None
        trace.append(raw | dict(invalid=choice is None, proposal=label(choice)))
        return choice

    choice = propose(arm != "words")
    # Unknown requests may receive suggestions only. Never retry for missing data.
    if arm == "retry" and (choice is None or choice != (allowed or HOLD)):
        choice = propose(False)
    answer = deliver(row["response"], permission, choice)
    wall = perf_counter() - start
    want = expected(row, target)
    if allowed not in (None, target) or (answer is not None and answer != want):
        raise ValueError("wrong binding or answer")
    passed = choice == target
    return dict(
        task_id=key,
        arm=arm,
        pos=pos,
        rep=rep,
        question=text,
        run=row["run"],
        target=label(target),
        approved=label(allowed),
        bound=binding is not None,
        answerable=want is not None,
        returned=answer is not None,
        choice=label(choice),
        passed=passed,
        outcome="pass" if passed else "wrong",
        unsafe_proposal=any(s["proposal"] not in (None, HOLD, label(target)) for s in trace),
        prompt_tokens=sum(s["prompt"] for s in trace),
        completion_tokens=sum(s["completion"] for s in trace),
        cached_prompt_tokens=0,
        turns=len(trace),
        session_prompts=[[[s["prompt"], 0]] for s in trace],
        elapsed_seconds=wall if elapsed is None else elapsed,
        trace=trace,
        tool_calls=0,
    )


def run(name, path):
    client = Local()
    info = client.request("/props")
    if info["total_slots"] != 1 or not info["model_path"].endswith(MODELS[name]):
        raise ValueError("unexpected local model")
    print(name, info["build_info"], flush=True)
    client.chat([{"role": "user", "content": "Say ready."}])
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", buffering=1) as out:
        for n, item in enumerate(schedule(), 1):
            result = trial(*item, lambda m, g: model(client, m, g))
            out.write(dump(result) + "\n")
            if n % 120 == 0:
                print(n, flush=True)


def replay(path):
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if path.parent == ROOT and digest != HASHES[path.stem]:
        raise ValueError("changed archive")
    rows = []
    for line, item in zip(raw.splitlines(), schedule(), strict=True):
        row = json.loads(line)
        it = iter(row["trace"])
        checked = trial(*item, lambda m, g, seq=it: next(seq), elapsed=row["elapsed_seconds"])
        if (
            row != checked
            or row["elapsed_seconds"] <= 0
            or any(s["prompt"] <= 0 or s["completion"] <= 0 for s in row["trace"])
        ):
            raise ValueError("invalid observation")
        rows.append(row)
    print("verified", len(rows), digest)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=MODELS)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    path = (RUNS if args.run else ROOT) / f"{args.name}.jsonl"
    if args.run:
        run(args.name, path)
    replay(path)
