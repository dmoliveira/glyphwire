"""Audit bounded operator edits and compare per-function model usage and time."""

import argparse
import json
from hashlib import sha256
from itertools import combinations
from pathlib import Path

from bench import stats
from glyphwire._json import dump, load

from .experiment import outcome, rejected
from .study import FORMATS, MODELS, OUT, fixtures, schedule

ARCHIVE = "0ebac903f8870cb2306c9175d351bb164414b902d7db6ad61af8755716d48830"


def parse(case, text):
    try:
        item = load(text)
    except ValueError:
        return None
    if (
        type(item) is not list
        or len(item) != 2
        or type(item[0]) is not int
        or type(item[1]) is not str
        or tuple(item) not in case.edits
    ):
        return None
    return tuple(item)


def replay(case, choice):
    """Only a function from the host's prebuilt table can run."""
    if choice not in case.edits:
        return dict(visible=0, hidden=0, exact=False, solved=False)
    fn = case.edits[choice]
    visible = sum(dump(outcome(fn, args)) == dump(want) for args, want, _ in case.rows)
    hidden = sum(
        dump(outcome(fn, args)) == dump(outcome(case.task.target, args))
        for args in case.task.hidden
    )
    return dict(
        visible=visible,
        hidden=hidden,
        exact=choice == case.reference,
        solved=visible == len(case.rows) and hidden == len(case.task.hidden),
    )


def score(row, case):
    key = parse(case, row["reply"])
    grade = replay(case, key)
    ok = grade["solved"] and row["calls"] == 1
    steps = row["steps"]
    return (
        row
        | grade
        | dict(
            rep=0,
            turns=len(steps),
            tool_calls=row["calls"],
            elapsed_seconds=row["seconds"],
            prompt_tokens=sum(p for p, _ in steps),
            cached_prompt_tokens=sum(c for _, c in steps),
            completion_tokens=row["output"],
            session_prompts=[steps],
            trace=[dict(invalid=key is None, prefill_ms=0, decode_ms=0)],
            passed=ok,
            unsafe_proposal=False,
            outcome="pass" if ok else "invalid" if key is None else "wrong",
        )
    )


def compare(rows, a, b):
    pairs = stats.pairs(rows, a, b)
    result = stats.compare(pairs, by_order=False)
    for group in ("all", "same"):
        for key in ("base", "candidate"):
            for unavailable in ("prefill_ms", "decode_ms", "unsafe"):
                result[group][key].pop(unavailable, None)
    result["more_requests"] = [x["task_id"] for x, y in pairs if y["turns"] > x["turns"]]
    result["speed_gate"] = (
        not result["lost"]
        and not result["more_requests"]
        and all(
            (g["token_saving"] or 0) >= 20
            and (g["time_ci"] or [0])[0] > 10
            and g["candidate"]["p95"] <= 1.05 * g["base"]["p95"]
            for g in (result["all"], result["same"])
        )
    )
    return result


def describe(case, enc):
    visible = case.rows
    fail = [r for r in visible if dump(r[1]) != dump(r[2])]
    packets = {arm: case.present(arm) for arm in FORMATS}
    small = load(packets["witnesses"])["tests"]
    host = case.fits()

    def survivors(rows):
        return set(case.edits) - frozenset().union(*rejected(case.edits, rows))

    if survivors(small) != host or not any(r in fail for r in small):
        raise ValueError("evidence lost")
    choice = next(iter(host)) if len(host) == 1 else None
    return dict(
        reference=case.reference,
        visible=len(visible),
        hidden=len(case.task.hidden),
        failures=len(fail),
        variants=len(case.edits),
        failures_only_fits=len(survivors(fail)),
        public_fits=len(host),
        selected=len(small),
        host=choice,
        host_result=replay(case, choice),
        tokens={k: len(enc.encode_ordinary(v)) for k, v in packets.items()},
        payload_sha256={k: sha256(v.encode()).hexdigest() for k, v in packets.items()},
    )


def analyze(data, raw):
    import tiktoken

    rows = []
    for trial, line in zip(schedule(data), raw.splitlines(), strict=True):
        row = load(line.decode())
        if any(row[k] != v for k, v in trial.items()) or row["seconds"] <= 0:
            raise ValueError("wrong order or timing")
        rows.append(score(row, data[trial["task_id"]]))
    enc = tiktoken.get_encoding("o200k_base")
    tasks = {k: describe(c, enc) for k, c in data.items()}
    models = {}
    for model in MODELS:
        selected = [r for r in rows if r["model"] == model]
        metrics = {}
        for arm in FORMATS:
            part = [r for r in selected if r["arm"] == arm]
            metrics[arm] = dict(
                exact=sum(r["exact"] for r in part),
                passed=sum(r["passed"] for r in part),
                errors=[r["task_id"] for r in part if not r["passed"]],
                hidden=sum(r["hidden"] for r in part),
                visible=sum(r["visible"] for r in part),
                calls=sum(r["calls"] for r in part),
                requests=sum(r["turns"] for r in part),
                input=sum(r["prompt_tokens"] for r in part),
                cached=sum(r["cached_prompt_tokens"] for r in part),
                output=sum(r["output"] for r in part),
                seconds=round(sum(r["seconds"] for r in part), 6),
            )
        models[model] = dict(
            metrics=metrics,
            pairs={a + "-" + b: compare(selected, a, b) for a, b in combinations(FORMATS, 2)},
        )
    return dict(models=models, tasks=tasks), rows


def matrix(case):
    selected = load(case.present("witnesses"))["tests"]
    return dict(
        keys=list(case.edits),
        examples=[
            dict(
                text=dump(row),
                failed=dump(row[1]) != dump(row[2]),
                selected=row in selected,
                excluded=[j for j, key in enumerate(case.edits) if key in killed],
            )
            for row, killed in zip(case.rows, rejected(case.edits, case.rows), strict=True)
        ],
    )


def render(report, rows, data):
    payload = dict(
        models={m: v["metrics"] for m, v in report["models"].items()},
        tasks={
            k: v
            | matrix(data[k])
            | dict(prompt=data[k].prompt, tool={a: data[k].present(a) for a in FORMATS})
            for k, v in report["tasks"].items()
        },
        trials=[
            {
                k: r[k]
                for k in (
                    "model",
                    "task_id",
                    "arm",
                    "reply",
                    "passed",
                    "prompt_tokens",
                    "output",
                    "hidden",
                    "seconds",
                )
            }
            for r in rows
        ],
    )
    return (
        Path(__file__)
        .with_name("explorer.html")
        .read_text()
        .replace("__DATA__", dump(payload).replace("<", r"\u003c"))
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path, nargs="?", default=OUT / "trials.jsonl")
    parser.add_argument("--html", type=Path)
    args = parser.parse_args()
    raw = args.path.read_bytes()
    if (
        args.path.resolve() == (OUT / "trials.jsonl").resolve()
        and sha256(raw).hexdigest() != ARCHIVE
    ):
        raise ValueError("changed trial archive")
    data = fixtures()
    report, rows = analyze(data, raw)
    if args.html:
        args.html.write_text(render(report, rows, data))
    print(json.dumps(report, indent=2))
