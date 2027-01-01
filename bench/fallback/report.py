"""Derive matched policy costs from actual requests, including every failed attempt."""

import json
from collections import Counter, defaultdict
from random import Random

from glyphwire._json import load
from scripts.evaluate_efficiency import compare_results

from ..stats import percentile, saving
from ..upstream.patches import identity
from .cases import OUT
from .ledger import jobs, outcome, require
from .protocol import MODELS, PINS, view

COSTS = ("tokens", "input", "cached", "uncached", "output", "generation", "gate", "elapsed")
COUNTS = (
    "turns",
    "retries",
    "accepted",
    "passed",
    "escapes",
    "rescued",
    "exhausted",
    "regressions",
)


def aggregate(records, grades):
    r = records[0]
    live = records[-1]
    grade = grades[-1]
    accepted = not live["failed"]
    passed = accepted and not grade["failed"]
    sessions = [row["steps"] for row in records]
    prompts = sum(v for steps in sessions for v, _ in steps)
    cached = sum(v for steps in sessions for _, v in steps)
    out = sum(row["output"] for row in records)
    task = r["task"]
    return dict(
        task=task,
        project=PINS[task]["slug"],
        model=r["model"],
        block=r["block"],
        first=r["first"],
        job=r["job"],
        pos=r["pos"],
        changed=view(task, "full") != view(task, "short"),
        id=f"{r['block']}/{task}/{r['model']}",
        passed=passed,
        accepted=accepted,
        escapes=accepted and not passed,
        retries=len(records) - 1,
        rescued=len(records) == 2 and passed,
        exhausted=len(records) == 2 and not accepted,
        regressions=sum(any(i > 0 for i in a["failed"]) for a in records),
        turns=sum(map(len, sessions)),
        sessions=sessions,
        tokens=prompts + out,
        input=prompts,
        cached=cached,
        uncached=prompts - cached,
        output=out,
        **{k: round(sum(row[k] for row in records), 6) for k in ("generation", "gate", "elapsed")},
    )


def bind(raw, hidden):
    grades = iter(map(load, hidden.splitlines()))
    results = []
    first = []
    for attempts in jobs(raw):
        checked = []
        for row in attempts:
            g = next(grades, None)
            require(
                g
                and g["job"] == row["job"]
                and g["attempt"] == row["attempt"]
                and g["reply_hash"] == identity(row["reply"]),
                "unpaired hidden grade",
            )
            outcome(g, row["task"], row["reply"], True)
            checked.append(g)
        results.append(aggregate(attempts, checked))
        first.append(aggregate(attempts[:1], checked[:1]))
    require(next(grades, None) is None, "trailing grade")
    return results, first


def total(rows):
    result = {k: round(sum(r[k] for r in rows), 6) for k in COSTS + COUNTS}
    for k in ("elapsed", "generation", "gate"):
        result[k + "_quantiles"] = {
            str(p): percentile([r[k] for r in rows], p / 100) for p in (50, 95, 99)
        }
    return dict(n=len(rows), **result)


def pair(rows, other=None):
    left = {r["id"]: r for r in rows if r["first"] == "full"}
    right = {r["id"]: r for r in (rows if other is None else other) if r["first"] == "short"}
    require(left.keys() == right.keys() and len(left) * 2 == len(rows), "unmatched jobs")
    return [(left[k], right[k]) for k in sorted(left)]


def summarize(pairs):
    left, right = [total([p[i] for p in pairs]) for i in range(2)]

    def flag(fn):
        return [a["id"] for a, b in pairs if fn(a, b)]

    return dict(
        full=left,
        short=right,
        saved={k: saving(left[k], right[k]) for k in COSTS if left[k]},
        losses=flag(lambda a, b: a["passed"] and not b["passed"]),
        gains=flag(lambda a, b: b["passed"] and not a["passed"]),
        extra_turns=flag(lambda a, b: b["turns"] > a["turns"] and b["passed"] >= a["passed"]),
        both_passed=sum(a["passed"] and b["passed"] for a, b in pairs),
        token_wins=sum(b["tokens"] < a["tokens"] for a, b in pairs),
        time_wins=sum(b["elapsed"] < a["elapsed"] for a, b in pairs),
    )


def evaluate(pairs):
    def row(r):
        return dict(
            task_id=r["id"],
            passed=r["passed"],
            turns=r["turns"],
            tool_calls=0,
            prompt_tokens=r["input"],
            cached_prompt_tokens=r["cached"],
            completion_tokens=r["output"],
            elapsed_seconds=r["elapsed"],
            session_prompts=r["sessions"],
        )

    return compare_results(
        {"baseline": [row(a) for a, b in pairs], "candidate": [row(b) for a, b in pairs]},
        compact=True,
    )


def intervals(pairs, draws=100_000):
    if not pairs:
        return {}
    groups = defaultdict(list)
    for a, b in pairs:
        groups[a["task"]].append((a, b))
    keys = ("tokens", "elapsed", "generation")
    units = {
        k: [(sum(a[k] for a, b in group), sum(b[k] for a, b in group)) for group in groups.values()]
        for k in keys
    }
    rng = Random(2020)
    samples = {k: [] for k in keys}
    for _ in range(draws):
        take = rng.choices(range(len(groups)), k=len(groups))
        for k, items in units.items():
            before = sum(items[i][0] for i in take)
            after = sum(items[i][1] for i in take)
            samples[k].append(100 * (1 - after / before))
    return {
        k: [round(percentile(data, p), 3) for p in (0.025, 0.975)] for k, data in samples.items()
    }


def analysis(raw, grades, draws=100_000):
    rows, first = bind(raw, grades)
    pairs = pair(rows)
    primary = summarize(pairs)
    shared = [(a, b) for a, b in pairs if a["passed"] and b["passed"]]
    models = {
        (str(block), model): [
            (a, b) for a, b in pairs if a["block"] == block and a["model"] == model
        ]
        for block in (1, 2)
        for model in MODELS
    }
    groups = {"/".join(k): summarize(v) for k, v in models.items()}
    saved = all(r["saved"][k] > 0 for r in groups.values() for k in ("tokens", "uncached"))
    reliable = bool(
        saved
        and not primary["losses"]
        and not primary["extra_turns"]
        and not primary["short"]["escapes"]
    )
    ci = intervals(pairs, draws)
    same = ci if shared == pairs else intervals(shared, draws)
    time_checks = {
        k: summarize([(a, b) for a, b in v if a["passed"] and b["passed"]])["saved"].get("elapsed")
        for k, v in (("/".join(k), v) for k, v in models.items())
    }
    speed = bool(
        reliable
        and same
        and same["elapsed"][0] > 0
        and all(v and v > 0 for v in time_checks.values())
    )

    def by(field):
        return {
            str(key): summarize([(a, b) for a, b in pairs if a[field] == key])
            for key in sorted({a[field] for a, b in pairs})
        }

    def contrast(p):
        return summarize(p) | dict(efficiency=evaluate(p))

    return dict(
        hashes=dict(
            live=identity(raw),
            grades=identity(grades),
            **{key: identity((OUT / (key + ".json")).read_text()) for key in ("pins", "preflight")},
        ),
        status=dict(Counter(load(line)["check"] for line in raw.splitlines())),
        totals=primary,
        efficiency=evaluate(pairs),
        first_attempts=contrast(pair(first)),
        short_vs_single_full=contrast(pair(first, rows)),
        intervals=ci,
        shared=summarize(shared),
        shared_intervals=same,
        blocks=by("block"),
        models=by("model"),
        groups=groups,
        shared_time_by_group=time_checks,
        issues=by("task"),
        changed=by("changed"),
        leave_out={
            project: summarize([(a, b) for a, b in pairs if a["project"] != project])["saved"]
            for project in sorted({r["project"] for r in rows})
        },
        draws=draws,
        token_savings=saved,
        reliable=reliable,
        speed=speed,
        rows=rows,
    )


if __name__ == "__main__":
    print(
        json.dumps(
            analysis((OUT / "live.jsonl").read_text(), (OUT / "grades.jsonl").read_text()), indent=2
        )
    )
