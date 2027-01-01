"""Re-execute every edit against pinned code, including failed attempts."""

import json
import sys
from collections import Counter
from itertools import product
from math import isfinite
from pathlib import Path
from random import Random

from glyphwire._json import dump, load

from ..agents.study import digest
from ..dispatch.report import compare
from ..stats import percentile, saving
from .study import ARMS, MODELS, OUT, REPEAT, TASKS, Workspace, feedback, prompt, schedule

COUNTS = "passed exact first_correct first_exact retried attempts invalid bad_ack turns calls tokens uncached cached output seconds public hidden".split()


def validate(ok, why):
    if not ok:
        raise ValueError(why)


def score(record, p, names):
    validate(p.items() <= record.items(), "schedule")
    attempts = record["sessions"]
    validate(1 <= len(attempts) <= 2, "attempts")
    previous = None
    steps = []
    invalid = bad_ack = 0
    for i, r in enumerate(attempts):
        ws = Workspace(p, names)
        validate(r["prompt"] == digest(prompt(ws, previous)), "prompt")
        validate(type(r["calls"]) is int and r["calls"] == len(r["trace"]) <= 8, "tools")
        validate(type(r["output"]) is int and r["output"] > 0 and type(r["reply"]) is str, "reply")
        validate(
            len(r["steps"]) >= 1
            and all(type(a) is type(b) is int and 0 <= b <= a for a, b in r["steps"]),
            "usage",
        )
        validate(isfinite(r["seconds"]) and r["seconds"] > 0, "time")
        for action in r["trace"]:
            args = action["args"]
            validate(type(args) is dict and all(type(v) is str for v in args.values()), "arguments")
            ws.call(action["tool"], args)
        validate(dump(ws.trace) == dump(r["trace"]), "tool replay")
        g = ws.grade(r["reply"])
        validate(dump(g) == dump(r["grade"]), "grade")
        validate((i == 0 and g["status"] != "green") == (i + 1 < len(attempts)), "retry decision")
        if i == 0:
            first = g
        previous = feedback(ws, r["reply"])
        invalid += g["status"] in ("invalid", "missing")
        bad_ack += g["ack"] is False
        steps.append(r["steps"])
    elapsed = record["elapsed"]
    validate(
        isfinite(elapsed) and elapsed >= sum(s["seconds"] for s in attempts) - 0.000002, "elapsed"
    )
    prompt_count = sum(a for session in steps for a, _ in session)
    cached = sum(b for session in steps for _, b in session)
    output = sum(s["output"] for s in attempts)
    calls = sum(s["calls"] for s in attempts)
    return dict(
        **p,
        task_id=p["task"],
        rep=p.get("block", 1) - 1,
        first_correct=first["passed"],
        first_exact=first["exact"],
        passed=g["passed"],
        exact=g["exact"],
        retried=len(attempts) > 1,
        attempts=len(attempts),
        invalid=invalid,
        bad_ack=bad_ack,
        turns=sum(map(len, steps)),
        calls=calls,
        tool_calls=calls,
        dep_reads=0,  # no dependency tool in this benchmark
        contexts=sum(a["tool"] == "read" for s in attempts for a in s["trace"]),
        prompt_tokens=prompt_count,
        cached_prompt_tokens=cached,
        completion_tokens=output,
        session_prompts=steps,
        tokens=prompt_count + output,
        cached=cached,
        uncached=prompt_count - cached,
        output=output,
        seconds=elapsed,
        elapsed_seconds=elapsed,
        public=g["public"],
        hidden=g["hidden"],
        edits=[[name, *edit] for name, edit in ws.changes.items()],
    )


def totals(rows, arms):
    result = {}
    for arm in arms:
        selected = [r for r in rows if r["arm"] == arm]
        result[arm] = dict(
            n=len(selected),
            **{k: round(sum(r[k] for r in selected), 6) for k in COUNTS},
            **{
                f"p{q}": percentile([r["seconds"] for r in selected], q / 100) for q in (50, 95, 99)
            },
        )
    return result


def sensitivity(rows, base, cand, draws=100000):
    pairs = {}
    deltas = {}
    for r in rows:
        if r["arm"] not in (base, cand):
            continue
        i = int(r["arm"] == cand)
        bucket = pairs.setdefault(r["task"], [[0, 0], [0, 0]])
        bucket[i][0] += r["seconds"]
        bucket[i][1] += r["tokens"]
        deltas.setdefault(r["task"] + "/" + r["model"] + "/" + str(r["rep"] + 1), [0, 0])[i] = r[
            "seconds"
        ]
    result = {}
    for field, j in (("time", 0), ("tokens", 1)):
        vals = [(u[j], v[j]) for u, v in pairs.values()]
        rng = Random(18127)
        samples = []
        for _ in range(draws):
            sample = rng.choices(vals, k=len(vals))
            samples.append(saving(sum(a for a, _ in sample), sum(b for _, b in sample)))
        diffs = [u - v for u, v in vals]
        obs = abs(sum(diffs))
        flips = [
            abs(sum(a * b for a, b in zip(diffs, bits, strict=True)))
            for bits in product((-1, 1), repeat=len(vals))
        ]
        result[field] = dict(
            ci=[percentile(samples, q) for q in (0.025, 0.975)],
            sign_flip=sum(s >= obs - 1e-8 for s in flips) / len(flips),
            leave_one_out={
                key: saving(
                    sum(u for i, (u, v) in enumerate(vals) if i != k),
                    sum(v for i, (u, v) in enumerate(vals) if i != k),
                )
                for k, key in enumerate(pairs)
            },
        )
    return result | dict(
        draws=draws, seed=18127, pairs={k: round(a - b, 6) for k, (a, b) in deltas.items()}
    )


def analyze(raw, tasks=TASKS, arms=ARMS):
    rows = [
        score(load(line), p, tasks[p["task"]])
        for p, line in zip(schedule(tasks, arms), raw.splitlines(), strict=True)
    ]
    return summarize(rows, arms) | dict(sha256=digest(raw), rows=rows)


def summarize(rows, arms):
    models = {m: totals([r for r in rows if r["model"] == m], arms) for m in MODELS}
    vs = {}
    comparisons = (
        (
            ("rows", "both"),
            ("rows", "groups"),
            ("rows", "final"),
            ("groups", "both"),
            ("final", "both"),
        )
        if arms == ARMS
        else (arms,)
    )
    for a, b in comparisons:
        comp = compare(rows, a, b)
        arm_a = {(r["task"], r["model"], r["rep"]): r for r in rows if r["arm"] == a}
        losses = [
            r["task"] + "/" + r["model"] + "/" + str(r["rep"] + 1)
            for r in rows
            if r["arm"] == b
            and any(
                arm_a[r["task"], r["model"], r["rep"]][k] and not r[k]
                for k in ("first_exact", "exact")
            )
        ]
        comp["exact_losses"] = losses
        comp["quality_and_tokens"] = not (
            comp["extra_requests"] or comp["losses"] or losses
        ) and all(
            model[b][key] < model[a][key]
            for model in models.values()
            for key in ("tokens", "uncached")
        )
        comp["timing_signal"] = comp["time_ci"][0] > 0 and all(
            m[b]["seconds"] < m[a]["seconds"] for m in models.values()
        )
        vs[a + "-" + b] = comp
    return dict(
        totals=totals(rows, arms),
        models=models,
        comparisons=vs,
        sensitivity=sensitivity(rows, arms[0], arms[-1]),
        outcomes=dict(
            Counter(
                "exact" if r["exact"] else "other_green" if r["passed"] else "failed" for r in rows
            )
        ),
    )


def combined(primary, repeat):
    rows = [r for report in (primary, repeat) for r in report["rows"] if r["arm"] in REPEAT]
    for r in rows:
        side = [
            j
            for j in rows
            if j["task"] == r["task"] and j["model"] == r["model"] and j["arm"] == r["arm"]
        ]
        validate(len(side) == 2 and side[0]["rep"] != side[1]["rep"], "block mismatch")
    for task in TASKS:
        for model in MODELS:
            orders = [
                tuple(
                    r["arm"]
                    for r in rows
                    if r["task"] == task and r["model"] == model and r["rep"] == rep
                )
                for rep in (0, 1)
            ]
            validate(len(orders[0]) == 2 and orders[0] == orders[1][::-1], "not reversed")
    pooled = summarize(rows, REPEAT)

    def gate(block):
        c = block["comparisons"]["rows-both"]
        return c["quality_and_tokens"] and c["timing_signal"]

    result = dict(repeatable=gate(primary) and gate(repeat), pooled=pooled)
    # Descriptive sensitivity only. Dropping a retry would bias the headline.
    for key in ("single", "double", "no_retries", "rows_first", "both_first"):
        pairs = {}
        for row in rows:
            pairs.setdefault((row["task"], row["model"], row["rep"]), []).append(row)

        def keep(pair, selector=key):
            if selector == "no_retries":
                return not any(r["retried"] for r in pair)
            if selector.endswith("_first"):
                return pair[0]["arm"] == selector.split("_")[0]
            return len(TASKS[pair[0]["task"]]) == (1 if selector == "single" else 2)

        subset = [r for pair in pairs.values() if keep(pair) for r in pair]
        result[key] = dict(totals=totals(subset, REPEAT), saved=compare(subset, *REPEAT)["saved"])
    return result


if __name__ == "__main__":
    args = [s for s in sys.argv[1:] if not s.startswith("--")]
    repeated = "--repeat" in sys.argv
    if "--combined" in sys.argv:
        result = combined(
            *(json.loads((OUT / name).read_text()) for name in ("summary.json", "repeat.json"))
        )
    else:
        path = Path(args[0]) if args else OUT / ("repeat.jsonl" if repeated else "trials.jsonl")
        result = analyze(path.read_text(), arms=REPEAT if repeated else ARMS)
    print(json.dumps(result, indent=2))
