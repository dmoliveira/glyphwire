"""Verify the call schedule and outcomes, then compute issue-paired comparisons."""

import json
from collections import Counter, defaultdict
from itertools import combinations
from random import Random

from glyphwire._json import dump, load

from ..evidence.client import MODELS
from ..fallback.report import evaluate, total
from ..stats import percentile
from ..upstream.patches import identity
from .protocol import ARMS, PINS, view
from .sources import OUT
from .trial import controls, references, require, validate, walk

FILES = ("live", "controls", "grades")


def aggregate(rows, grades):
    r, final = rows[0], rows[-1]
    accepted = not final["failed"]
    passed = accepted and not grades[-1]["failed"]
    key = r["task"]
    sessions = [x["steps"] for x in rows]
    tokens = sum(n for steps in sessions for n, c in steps)
    cached = sum(c for steps in sessions for n, c in steps)
    output = sum(x["output"] for x in rows)
    return dict(
        task=key,
        model=r["model"],
        arm=r["arm"],
        job=r["job"],
        pos=r["pos"],
        id=key + "/" + r["model"],
        project=PINS[key]["slug"],
        changed=view(key, "full") != view(key, "trim"),
        turns=sum(map(len, sessions)),
        sessions=sessions,
        tokens=tokens + output,
        input=tokens,
        output=output,
        uncached=tokens - cached,
        cached=cached,
        accepted=accepted,
        passed=passed,
        retries=len(rows) - 1,
        escapes=accepted and not passed,
        rescued=len(rows) > 1 and passed,
        exhausted=len(rows) > 1 and not accepted,
        regressions=sum(
            1 for x in rows if x["observed"] is not None and any(i > 0 for i in x["failed"])
        ),
        **{k: round(sum(a[k] for a in rows), 6) for k in ("generation", "gate", "elapsed")},
    )


def bind(raw):
    live, side, grades = [[load(line) for line in data.splitlines()] for data in raw]
    refs = references()
    jobs = list(walk(live))
    control = list(controls(jobs, side))
    require(len(grades) == len(live) + len(side), "grade count")
    require(len({r["job"] for r in live}) == len(jobs), "job count")
    for row, g in zip(live + control, grades, strict=True):
        require(
            set(g) == {"record", "status", "patch", "normalized", "check", "observed", "failed"},
            "unexpected grade keys",
        )
        require(g["record"] == identity(dump(row)), "changed record")
        validate(row | g, refs[row["task"]], True)
        require(row["steps"] and len(row["steps"]) == 1, "unexpected turn")
    output = []
    initial = []
    extra = []
    trace = {}
    n = 0
    for rows in jobs:
        matched = grades[n : n + len(rows)]
        trace[rows[0]["job"]] = list(zip(rows, matched, strict=True))
        output.append(aggregate(rows, matched))
        initial.append(aggregate(rows[:1], matched[:1]))
        n += len(rows)
    for r, g in zip(control, grades[n:], strict=True):
        logged, grade = trace[r["job"]][1]
        extra.append((aggregate([r], [g]), aggregate([logged], [grade])))
    return output, initial, extra, trace


def summary(rows):
    return {arm: total([r for r in rows if r["arm"] == arm]) for arm in ARMS}


def pair(rows, a, b):
    by = {(r["arm"], r["id"]): r for r in rows}
    require(len(by) == len(rows), "duplicate observations")
    return [(r, by[b, r["id"]]) for r in rows if r["arm"] == a]


def compare(pairs):
    a, b = [total([p[i] for p in pairs]) for i in (0, 1)]
    fields = ("input", "output", "uncached", "tokens", "elapsed", "gate", "generation")
    return dict(
        n=len(pairs),
        base=a["passed"],
        candidate=b["passed"],
        saved={k: 100 * (1 - b[k] / a[k]) for k in fields if a[k]},
        less={k: sum(y[k] < x[k] for x, y in pairs) for k in fields},
        losses=[y["job"] for x, y in pairs if x["passed"] and not y["passed"]],
        gains=[y["job"] for x, y in pairs if y["passed"] and not x["passed"]],
        extra=[
            y["job"] for x, y in pairs if y["turns"] > x["turns"] and y["passed"] >= x["passed"]
        ],
        escapes=[y["job"] for x, y in pairs if y["escapes"]],
    )


def bootstrap(pairs, draws):
    # Resample independent issues, never individual model responses.
    groups = defaultdict(list)
    for a, b in pairs:
        groups[a["task"]].append((a, b))
    if not groups:
        return {}
    rng = Random(2100)
    keys = ("tokens", "elapsed", "generation")
    blocks = [
        tuple(sum(pair[side][k] for pair in rows) for k in keys for side in (0, 1))
        for rows in groups.values()
    ]
    trials = {k: [] for k in keys}
    for _ in range(draws):
        sums = list(map(sum, zip(*rng.choices(blocks, k=len(blocks)), strict=True)))
        for i, k in enumerate(keys):
            trials[k].append(100 * (1 - sums[2 * i + 1] / sums[2 * i]))
    return {k: [percentile(v, p) for p in (0.025, 0.975)] for k, v in trials.items()}


def comparison(rows, first, a, b, draws):
    pairs = pair(rows, a, b)
    shared = [(x, y) for x, y in pairs if x["passed"] and y["passed"]]
    stats = compare(pairs)
    models = {m: compare([(x, y) for x, y in pairs if x["model"] == m]) for m in MODELS}
    shared_models = {m: compare([(x, y) for x, y in shared if x["model"] == m]) for m in MODELS}
    reliable = not (stats["extra"] or stats["losses"] or stats["escapes"]) and all(
        v["saved"][k] > 0 for v in models.values() for k in ("tokens", "uncached")
    )
    out = stats | dict(
        models=models,
        shared=compare(shared),
        shared_models=shared_models,
        first=compare(pair(first, a, b)),
        reliable=reliable,
        efficiency=evaluate(pairs),
        leave_project_out={
            s: compare([(x, y) for x, y in pairs if x["project"] != s])["saved"]
            for s in sorted({r["project"] for r in rows})
        },
        first_by_position={
            str(pos): compare([(x, y) for x, y in pairs if y["pos"] == pos]) for pos in range(3)
        },
        with_prose=compare([(x, y) for x, y in pairs if x["changed"]]),
        no_prose=compare([(x, y) for x, y in pairs if not x["changed"]]),
    )
    if draws:
        ci = bootstrap(pairs, draws)
        same = bootstrap(shared, draws)
        speed = (
            reliable
            and all(v["saved"].get("elapsed", 0) > 0 for v in shared_models.values())
            and ci["elapsed"][0] > 0
            and same.get("elapsed", [0])[0] > 0
        )
        out.update(intervals=ci, shared_intervals=same, speed=speed)
    return out


def exception_sensitivity(trace):
    """Post hoc only. Hold fixed the replies and the actual number of attempts."""
    refs = references()
    changed = []
    for job, group in trace.items():
        live, grade = group[-1]
        if live["observed"] is None or grade["observed"] is None:
            continue
        target = refs[live["task"]]["fixed"]
        actual = live["observed"] + grade["observed"]
        mismatch = [i for i, (x, y) in enumerate(zip(actual, target, strict=True)) if x != y]
        if mismatch and all(actual[i][0] == target[i][0] == "raise" for i in mismatch):
            changed.append(
                dict(
                    job=job,
                    task=live["task"],
                    arm=live["arm"],
                    model=live["model"],
                    indexes=mismatch,
                )
            )
    return changed


def analysis(raw, draws=100000):
    rows, first, side, trace = bind(raw)
    all_attempts = [(a, h) for job in trace.values() for a, h in job]
    limits = {}
    for n in (1, 3, 7):
        accepted = [(x, g) for x, g in all_attempts if not any(i < n for i in x["failed"])]
        limits[str(n)] = dict(
            accepted=len(accepted),
            hidden_failures=sum(bool(g["failed"]) for x, g in accepted),
            extra_checks_reject=[(x["job"], x["attempt"]) for x, g in accepted if x["failed"]],
            missed=[(x["job"], x["attempt"]) for x, g in accepted if g["failed"]],
        )
    return dict(
        digests={k: identity(v) for k, v in zip(FILES, raw, strict=True)},
        draws=draws,
        attempts=len(all_attempts),
        distinct=len({x["patch"] for x, g in all_attempts if x["patch"]}),
        problems=len(PINS),
        projects=len({x["slug"] for x in PINS.values()}),
        totals=summary(rows),
        initial=summary(first),
        models={m: summary([r for r in rows if r["model"] == m]) for m in MODELS},
        comparisons={
            a + "_" + b: comparison(rows, first, a, b, draws) for a, b in combinations(ARMS, 2)
        },
        exception_only=exception_sensitivity(trace),
        limits=limits,
        statuses={
            a: dict(Counter(x["status"] for x, g in all_attempts if x["view"] == a)) for a in ARMS
        },
        conversions=[
            (x["job"], x["attempt"], x["normalized"], not x["failed"] and not g["failed"])
            for x, g in all_attempts
            if x["normalized"]
        ],
        diagnostic=dict(
            pairs=side,
            plain=total([r for r, s in side]),
            feedback=total([s for r, s in side]),
            difference=compare(side),
        ),
        loads=[percentile([x["load1"] for x, g in all_attempts], v) for v in (0, 0.5, 1)],
        rows=rows,
        first=first,
    )


def raw_files(root=OUT):
    return [(root / (f + ".jsonl")).read_text() for f in FILES]


if __name__ == "__main__":
    print(json.dumps(analysis(raw_files()), indent=2))
