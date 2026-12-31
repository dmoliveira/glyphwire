"""Verify Git history with independent tree reads and score completed Codex trials."""

import argparse
import hashlib
import json
import subprocess
from itertools import combinations
from pathlib import Path

from bench import stats
from bench.windows.study import TIP, WIDTH
from bench.windows.study import WINDOWS as TOTAL
from glyphwire._json import dump, load

from .study import ARMS, MODELS, OUT, PROMPT, cases, evidence, expected, schedule

ARCHIVE = "665b21758a5d0fbce30a4aed17636b88a3788b85c5a2b4ad1edeb91179a15610"


def tree(revision, names):
    raw = subprocess.check_output(
        [
            "git",
            "--no-replace-objects",
            "--literal-pathspecs",
            "ls-tree",
            "-z",
            revision,
            "--",
            *names,
        ]
    )
    return {
        path: entry for entry, path in (x.split("\t", 1) for x in raw.decode().split("\0") if x)
    }


def verify(w, case):
    names, review, activity = case
    root = TIP + f"~{(TOTAL - w - 1) * WIDTH}"
    trees = [tree(root + f"~{k}", names) for k in range(WIDTH, -1, -1)]
    for i in range(1, WIDTH + 1):
        for paths, base in [(review, 0), (activity, i - 1)]:
            changed = {p for p in names if trees[i].get(p) != trees[base].get(p)}
            if changed != set(paths[i - 1]).intersection(names):
                raise ValueError("inconsistent Git source")
    for arm in ARMS:
        payload = load(evidence(case, arm))
        for idx, p in enumerate(names):
            for j, field in enumerate(("differs_from_common_base", "touched_by_individual_commit")):
                actual = (
                    payload["pairs"][idx][j]
                    if arm == "bits"
                    else "".join(str(int(p in row)) for row in payload[field])
                )
                want = "".join(
                    str(int(trees[i].get(p) != trees[i - 1 if j else 0].get(p)))
                    for i in range(1, WIDTH + 1)
                )
                if actual != want:
                    raise ValueError("incomplete evidence")


def score(row, want):
    try:
        answer = load(row["reply"])
    except ValueError:
        answer = None
    valid = (
        type(answer) is list
        and len(answer) == len(want)
        and all(
            type(triple) is list
            and len(triple) == 3
            and all(type(x) is int and 0 <= x <= WIDTH for x in triple)
            for triple in answer
        )
    )
    correct = [
        valid and a == b for a, b in zip(answer if valid else [None] * len(want), want, strict=True)
    ]
    steps = row["steps"]
    passed = all(correct) and row["calls"] == 1
    return row | dict(
        rep=0,
        turns=len(steps),
        tool_calls=row["calls"],
        elapsed_seconds=row["seconds"],
        prompt_tokens=sum(p for p, _ in steps),
        cached_prompt_tokens=sum(c for _, c in steps),
        completion_tokens=row["output"],
        session_prompts=[steps],
        trace=[dict(invalid=not valid, prefill_ms=0, decode_ms=0)],
        passed=passed,
        unsafe_proposal=False,
        outcome="pass" if passed else "wrong" if valid else "invalid",
        correct=correct,
    )


def compare(rows, base, arm):
    pairs = stats.pairs(rows, base, arm)
    res = stats.compare(pairs, by_order=False)
    for group in ("all", "same"):
        for key in ("base", "candidate"):
            for missing in ("prefill_ms", "decode_ms", "unsafe"):
                res[group][key].pop(missing, None)
    res["lost_rows"] = []
    res["gained_rows"] = []
    res["more_requests"] = []
    for a, b in pairs:
        if b["turns"] > a["turns"]:
            res["more_requests"].append(a["task_id"])
        for i, (x, y) in enumerate(zip(a["correct"], b["correct"], strict=True)):
            if x != y:
                res["lost_rows" if x else "gained_rows"].append([a["task_id"], i])
    res["speed_gate"] = not any(res[k] for k in ("lost", "lost_rows", "more_requests")) and all(
        (g["token_saving"] or 0) >= 20
        and (g["time_ci"] or [0])[0] > 10
        and g["candidate"]["p95"] <= 1.05 * g["base"]["p95"]
        for g in (res["all"], res["same"])
    )
    return res


def explorer(summary, fixtures, rows):
    answers = {
        str(w): summary["answers"][w] | dict(evidence={arm: evidence(case, arm) for arm in ARMS})
        for w, case in fixtures.items()
    }
    payload = dict(
        answers=answers,
        prompt=PROMPT,
        trials=rows,
        models={
            model: dict(metrics=result["metrics"]) for model, result in summary["models"].items()
        },
    )
    template = Path(__file__).with_name("explorer.html").read_text()
    return template.replace("__DATA__", dump(payload).replace("<", r"\u003c"))


def analyze(path, html=None):
    raw = path.read_bytes()
    if (
        path.resolve() == (OUT / "trials.jsonl").resolve()
        and hashlib.sha256(raw).hexdigest() != ARCHIVE
    ):
        raise ValueError("changed observations")
    import tiktoken

    tokenizer = tiktoken.get_encoding("o200k_base")
    fixtures = dict(cases())
    for w, case in fixtures.items():
        verify(w, case)
    rows = []
    for trial, line in zip(schedule(), raw.splitlines(), strict=True):
        row = load(line.decode())
        if any(row[k] != v for k, v in trial.items()) or row["seconds"] <= 0:
            raise ValueError("unexpected trial")
        rows.append(score(row, expected(fixtures[row["task_id"]])))
    report = {}
    for model in MODELS:
        selected = [r for r in rows if r["model"] == model]
        metrics = {}
        for arm in ARMS:
            part = [r for r in selected if r["arm"] == arm]
            metrics[arm] = dict(
                tasks=sum(r["passed"] for r in part),
                rows=sum(sum(r["correct"]) for r in part),
                errors=[
                    [r["task_id"], i] for r in part for i, ok in enumerate(r["correct"]) if not ok
                ],
                input=sum(r["prompt_tokens"] for r in part),
                cached=sum(r["cached_prompt_tokens"] for r in part),
                output=sum(r["output"] for r in part),
                seconds=round(sum(r["seconds"] for r in part), 6),
                calls=sum(r["calls"] for r in part),
                requests=sum(r["turns"] for r in part),
            )
        report[model] = dict(
            metrics=metrics,
            pairs={a + "-" + b: compare(selected, a, b) for a, b in combinations(ARMS, 2)},
        )
    summary = dict(
        answers={w: dict(paths=c[0], expected=expected(c)) for w, c in fixtures.items()},
        models=report,
        tool_text_o200k={
            arm: sum(
                len(tokenizer.encode_ordinary(evidence(case, arm))) for case in fixtures.values()
            )
            for arm in ARMS
        },
    )
    if html is not None:
        html.write_text(
            explorer(summary, fixtures, [load(line.decode()) for line in raw.splitlines()])
        )
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path, nargs="?", default=OUT / "trials.jsonl")
    parser.add_argument("--html", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.path, args.html), indent=2))
