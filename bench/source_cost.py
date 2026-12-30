"""Replay the local cost of checking a trusted page. No CLI startup or model generation."""

import argparse
import hashlib
import json
import random
import statistics
import time
from collections import Counter
from pathlib import Path

from glyphwire import job_page
from glyphwire._json import dump

from .actions_report import CASES, DENY, ROOT, compatible, oracle
from .job_replies import pages

PREVIEW = "0ca2e2f410e00e1eca37c6aa474caee7f00a6d6a94473c9f5a12f5253ddf3f6a"
OBSERVATIONS = ROOT / "source-cost.jsonl"
ARMS = ("baseline", "candidate")
CLOCKS = ("baseline", "candidate", "baseline_cpu", "candidate_cpu")


def requests(preview=None):
    tasks = []
    for transfer in (False, True):
        for row in pages(transfer):
            run, attempt, page = row["run"], row["attempt"], row["response"]
            valid = compatible(run, attempt, page)
            for state, questions in CASES.items():
                for mode, question in enumerate(questions):
                    args = run, attempt, page, question
                    expected = oracle(page["jobs"], state, mode) if valid else None
                    result = job_page.answer(*args)
                    if expected is None:
                        if result["status"] != "defer":
                            raise ValueError("expected a hold")
                    elif dump(result) != dump(expected):
                        raise ValueError("unexpected answer")
                    if preview is not None:
                        if dump(preview.answer(*args)) != dump(result):
                            raise ValueError("preview and current results differ")
                        if expected is not None and dump(preview.make_binding(*args)) != dump(
                            job_page.make_binding(*args)
                        ):
                            raise ValueError("different producer binding")
                    tasks.append((f"{run}-{attempt}-{state}-{mode}", args, result))
            for text in DENY:
                args = run, attempt, page, text
                reply = job_page.answer(*args)
                if reply["status"] != "defer" or (
                    preview is not None and preview.answer(*args) != reply
                ):
                    raise ValueError("unsupported request")
    if len(tasks) != 1200 or len({name for name, _, _ in tasks}) != len(tasks):
        raise ValueError("unexpected sample size")
    random.Random(420734).shuffle(tasks)
    return tasks


def schedule(tasks):
    for sweep, items in enumerate((tasks, tasks[::-1])):
        for task, args, result in items:
            reverse = (int(hashlib.sha256(task.encode()).hexdigest(), 16) % 2) ^ sweep
            yield task, args, result, sweep, ARMS[::-1] if reverse else ARMS


def measure():
    # Installed only for a fresh run, from an explicit checkout of the preview.
    from preview_glyphwire import job_page as preview

    if hashlib.sha256(Path(preview.__file__).read_bytes()).hexdigest() != PREVIEW:
        raise ValueError("previous reader must match Git commit 76109ee")
    arms = dict(baseline=preview.answer, candidate=job_page.answer)
    for task, args, expected, sweep, order in schedule(requests(preview)):
        row = dict(task=task, sweep=sweep, order=order[0], outcome=expected["status"])
        for arm in order:
            func = arms[arm]
            cpu = time.process_time_ns()
            start = time.perf_counter_ns()
            result = func(*args)
            row[arm] = time.perf_counter_ns() - start
            row[arm + "_cpu"] = time.process_time_ns() - cpu
            if dump(result) != dump(expected):
                raise ValueError("mismatched result during timing")
        yield row


def verify(rows, tasks):
    for row, (task, _, expected, sweep, order) in zip(rows, schedule(tasks), strict=True):
        meta = dict(task=task, sweep=sweep, order=order[0], outcome=expected["status"])
        if (
            set(row) != set(meta) | set(CLOCKS)
            or type(row["sweep"]) is not int
            or any(row[k] != v for k, v in meta.items())
        ):
            raise ValueError("incorrect task, order or outcome")
        if any(type(row[k]) is not int or row[k] < 0 for k in CLOCKS):
            raise ValueError("invalid measurement")


def metrics(values):
    q = statistics.quantiles(values, n=100)
    return {
        "total_seconds": round(sum(values) / 1e9, 6),
        "p50_ms": round(q[49] / 1e6, 6),
        "p95_ms": round(q[94] / 1e6, 6),
        "p99_ms": round(q[98] / 1e6, 6),
    }


def report(rows, clock):
    a, b = ([row[arm + clock] for row in rows] for arm in ARMS)
    return dict(
        n=len(a),
        baseline=metrics(a),
        candidate=metrics(b),
        slower=sum(x < y for x, y in zip(a, b, strict=True)),
        saved_pct=round(100 - 100 * sum(b) / sum(a), 3) if sum(a) else None,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument(
        "--measure", type=Path, help="time a trusted preview, create a new JSONL file"
    )
    mode.add_argument("--read", type=Path, default=OBSERVATIONS, help="verify a recorded file")
    args = p.parse_args()
    if args.measure:
        with args.measure.open("x") as f:
            for row in measure():
                print(json.dumps(row), file=f)
    rows = [json.loads(line) for line in (args.measure or args.read).read_text().splitlines()]
    tasks = requests()
    verify(rows, tasks)
    print("Decisions before timing", dict(Counter(r["status"] for _, _, r in tasks)))
    for cost in ("", "_cpu"):
        for group in ("all", *ARMS):
            subset = [r for r in rows if group == "all" or r["order"] == group]
            print(cost or "elapsed", group, json.dumps(report(subset, cost)))


if __name__ == "__main__":
    main()
