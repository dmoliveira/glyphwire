"""Offline verification of the policy trace. No execution of replies or guest code."""

import math
from collections import Counter

from glyphwire._json import load

from .cases import TASKS, read
from .protocol import PINS, VIEWS, binding, parse, schedule, score_cases, view


def require(value, why):
    if not value:
        raise ValueError(why)


def reference():
    refs = read("preflight")
    require(set(TASKS) == set(PINS) == set(refs), "fixture set")
    for key, t in TASKS.items():
        case = refs[key]
        n = len(t["controls"]) + 1
        exprs = [t["example"], *t["controls"], *t["hidden"]]
        require(
            len(set(exprs)) == len(exprs) == len(case["base"]) == len(case["fixed"]), "case set"
        )
        diff = [
            i for i, (b, r) in enumerate(zip(case["base"], case["fixed"], strict=True)) if b != r
        ]
        require(
            diff == case["failed"] and len(diff) > 1 and diff[0] == 0 and diff[1] >= n,
            "bad reference",
        )
        for kind in VIEWS:
            view(key, kind)
    return refs


def outcome(row, task, reply, hidden=False):
    require(parse(task, reply).items() <= row.items(), "invalid proposal digest")
    observed = row["observed"]
    if row["status"] != "valid":
        require(row["check"] == "invalid" and observed is None, "evaluated invalid patch")
    elif row["check"] in ("scope", "guest"):
        require(observed is None, "unexpected outcome")
    else:
        require(
            row["check"] == "evaluated"
            and type(observed) is list
            and all(
                type(o) is list
                and len(o) == 2
                and o[0] in ("return", "raise")
                and type(o[1]) is str
                for o in observed
            ),
            "invalid observation",
        )
    require(row["failed"] == score_cases(task, observed, hidden), "incorrect outcome")


def usage(row):
    require(type(row["calls"]) is int and row["calls"] == 0, "tool use")
    require(
        type(row["output"]) is int
        and row["output"] > 0
        and type(row["steps"]) is list
        and row["steps"]
        and all(type(n) is type(c) is int and n > 0 and 0 <= c <= n for n, c in row["steps"]),
        "usage",
    )
    require(
        all(
            type(row[k]) in (int, float) and math.isfinite(row[k]) and row[k] > 0
            for k in ("generation", "seconds", "elapsed", "gate")
        ),
        "timing",
    )
    require(
        row["generation"] + 1e-6 >= row["seconds"]
        and abs(row["elapsed"] - row["generation"] - row["gate"]) < 1.1e-6,
        "timing sum",
    )


def jobs(raw, partial=False):
    reference_data = reference()
    observations = list(map(load, raw.splitlines()))
    index = 0
    for job, plan in enumerate(schedule(), 1):
        key = plan["task"]
        attempts = []
        for n in (1, 2):
            if index == len(observations) and partial:
                return
            require(index < len(observations), "missing attempt")
            row = observations[index]
            index += 1
            kind = plan["first"] if n == 1 else VIEWS[1 - VIEWS.index(plan["first"])]
            require((plan | dict(job=job, attempt=n, view=kind)).items() <= row.items(), "plan")
            require(row["prompt"] == binding(key, kind, reference_data[key]), "prompt")
            usage(row)
            outcome(row, key, row["reply"])
            attempts.append(row)
            if not row["failed"]:
                break
        yield attempts
    require(index == len(observations), "extra attempt")


def progress(raw):
    complete = list(jobs(raw, True))
    counter = Counter()
    for job in complete:
        counter[(job[0]["first"], "jobs")] += 1
        counter[(job[0]["first"], "retries")] += len(job) - 1
        counter[(job[0]["first"], "gate_pass")] += not job[-1]["failed"]
    return counter
