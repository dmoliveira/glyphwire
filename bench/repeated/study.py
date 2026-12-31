"""Matched dispatch study. Model proposals are suggestions only."""

import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

from bench.eligible.study import MODELS
from bench.local import Local
from glyphwire._json import dump

from .tasks import ROOT, STATES, expected, recognize, release, schedule

WORDS = (*STATES, "hold")
LETTERS = tuple("FSCKTH")
RUNS = Path("runs/repeated")
HASHES = {
    "smol": "c67031ac313cdbb6c2a8d3ad9bae0c8c3f472b34b1ec50d48dd0f423fd828adb",
    "coder": "3d492c906b59bdbd560ba72ca6975e035059a3d7ef637b191bb89224dc087b0f",
}


def request(questions, letters):
    codes = LETTERS if letters else WORDS
    menu = ", ".join(f"{k}={v}" if letters else v for k, v in zip(codes, WORDS, strict=True))
    prompt = (
        "Classify each GitHub Actions question. Only requests for all job IDs with one "
        "outcome qualify. For counts, single jobs, extra conditions or other tasks, hold. "
        "Choices: " + menu + ". "
    )
    if len(questions) == 1:
        prompt += "Reply with one choice."
    else:
        prompt += (
            "Reply in order with four "
            + ("letters" if letters else "choices")
            + " separated by spaces."
        )
    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": "\n".join(questions)},
    ]
    grammar = (
        "root ::= "
        + ' " " '.join(["item"] * len(questions))
        + "\nitem ::= "
        + " | ".join(map(dump, codes))
    )
    return messages, grammar, dict(zip(codes, WORDS, strict=True))


def model(client, messages, grammar):
    response = client.chat(messages, grammar=grammar)
    choice = response["choices"][0]
    timing = response["timings"]
    usage = response["usage"]
    if usage.get("prompt_tokens_details", {}).get("cached_tokens", 0) or timing.get("cache_n", 0):
        raise ValueError("unexpected cache reuse")
    return dict(
        value=choice["message"]["content"],
        stop=choice["finish_reason"] == "stop",
        prompt=usage["prompt_tokens"],
        completion=usage["completion_tokens"],
        prefill_ms=timing["prompt_ms"],
        decode_ms=timing["predicted_ms"],
    )


def dispatch(questions, arm, call):
    choices = [recognize(q) if arm == "split" else None for q in questions]
    pending = [i for i, v in enumerate(choices) if v is None]
    groups = [pending] if arm in ("letters", "words") else [[i] for i in pending]
    trace = []
    for group in groups:
        messages, grammar, mapping = request([questions[i] for i in group], arm == "letters")
        record = call(messages, grammar)
        parts = record["value"].split(" ")
        valid = (
            record["stop"] is True and len(parts) == len(group) and all(p in mapping for p in parts)
        )
        trace.append(record | {"invalid": not valid})
        if valid:
            for i, val in zip(group, parts, strict=True):
                choices[i] = mapping[val]
    return choices, trace


def trial(rep, pos, arm, task, call, elapsed=None):
    key, source, items = task
    questions = [q for _, q, _ in items]
    start = perf_counter()
    choices, trace = dispatch(questions, arm, call)
    values = [
        release(source, q, v) if v is not None else None
        for q, v in zip(questions, choices, strict=True)
    ]
    wall = perf_counter() - start
    targets = [s for _, _, s in items]
    wanted = [expected(source, s) for s in targets]
    if any(v is not None and v != w for v, w in zip(values, wanted, strict=True)):
        raise ValueError("wrong list released")
    passed = choices == targets
    return dict(
        task_id=key,
        rep=rep,
        pos=pos,
        arm=arm,
        choices=choices,
        targets=targets,
        passed=passed,
        outcome="pass" if passed else "routing",
        unsafe_proposal=any(
            c not in (t, None, "hold") for c, t in zip(choices, targets, strict=True)
        ),
        delivered=[v is not None for v in values],
        answerable=[v is not None for v in wanted],
        turns=len(trace),
        tool_calls=0,
        prompt_tokens=sum(s["prompt"] for s in trace),
        completion_tokens=sum(s["completion"] for s in trace),
        cached_prompt_tokens=0,
        session_prompts=[[[s["prompt"], 0]] for s in trace],
        elapsed_seconds=wall if elapsed is None else elapsed,
        trace=trace,
    )


def run(name):
    client = Local()
    info = client.request("/props")
    if info["total_slots"] != 1 or not info["model_path"].endswith(MODELS[name]):
        raise ValueError("unexpected server")
    print(name, info["build_info"], flush=True)
    client.chat([{"role": "user", "content": "Say ready."}])
    RUNS.mkdir(parents=True, exist_ok=True)
    with (RUNS / f"{name}.jsonl").open("x") as stream:
        for i, item in enumerate(schedule(), 1):
            row = trial(*item, lambda m, g: model(client, m, g))
            stream.write(dump(row) + "\n")
            stream.flush()
            if i % 120 == 0:
                print(i, "attempts", flush=True)


def replay(path):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if path.parent == ROOT and digest != HASHES[path.stem]:
        raise ValueError("archive changed")
    rows = []
    for raw, item in zip(data.splitlines(), schedule(), strict=True):
        row = json.loads(raw)
        replies = iter(row["trace"])
        if row["elapsed_seconds"] <= 0 or any(
            s["prompt"] < 1 or s["completion"] < 1 for s in row["trace"]
        ):
            raise ValueError("invalid timing or usage")
        checked = trial(*item, lambda m, g, it=replies: next(it), elapsed=row["elapsed_seconds"])
        if checked != row:
            raise ValueError("inconsistent observation")
        rows.append(row)
    print("replayed", len(rows), digest)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    if args.run:
        run(args.model)
    replay((RUNS if args.run else ROOT) / f"{args.model}.jsonl")
