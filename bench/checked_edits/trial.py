"""Charge actual calls in schedule order. Hidden grading is a separate command."""

import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

from glyphwire._json import dump, load

from ..evidence.client import connected
from ..fallback.ledger import require, usage
from ..upstream.patches import identity
from .cases import CASES, calls
from .guest import Engine
from .protocol import ARMS, PINS, decode, message, parse, schedule, view
from .sources import read


def references():
    refs = read("reference")
    require(list(refs) == list(PINS) == list(CASES), "fixture order")
    for key, ref in refs.items():
        q = calls(key)
        require(q == ref["cases"] and len(q) == len(set(q)), "case drift")
        require(len(ref["base"]) == len(ref["fixed"]) == len(q), "counts")
        changes = [
            i for i, (a, b) in enumerate(zip(ref["base"], ref["fixed"], strict=True)) if a != b
        ]
        require(
            changes == ref["changes"] and len(changes) > 1 and changes[0] == 0 and changes[1] >= 7,
            "inadequate fixture",
        )
        for mode in ARMS:
            view(key, mode)
    return refs


def results(ref, obs, hidden=False):
    truth = ref["fixed"][7:] if hidden else ref["fixed"][:7]
    if obs is None:
        return list(range(len(truth)))
    require(
        type(obs) is list
        and len(obs) == len(truth)
        and all(
            type(r) is list and len(r) == 2 and r[0] in ("return", "raise") and type(r[1]) is str
            for r in obs
        ),
        "observation",
    )
    return [i for i, (a, b) in enumerate(zip(truth, obs, strict=True)) if a != b]


def check(engine, key, mode, reply, ref, hidden=False):
    parsed = parse(key, mode, reply)
    obs = None
    status = "invalid"
    if parsed["patch"]:
        body, _ = decode(key, mode, reply)
        try:
            q = calls(key)
            obs = engine.run(key, body, q[7:] if hidden else q[:7])
            status = "evaluated"
        except ValueError:
            status = "guest"
    return dict(**parsed, check=status, observed=obs, failed=results(ref, obs, hidden))


def validate(row, ref, hidden=False):
    spec = parse(row["task"], row["view"], row["reply"])
    require(spec.items() <= row.items(), "changed edit")
    if row["patch"] is None:
        require(row["check"] == "invalid" and row["observed"] is None, "invalid patch")
    elif row["observed"] is None:
        require(row["check"] == "guest", "unchecked patch")
    else:
        require(row["check"] == "evaluated", "missing result")
    require(row["failed"] == results(ref, row["observed"], hidden), "false result")


def disabled(*args):
    raise RuntimeError("no tools")


def request(client, engine, meta, ref, failed):
    key = meta["task"]
    mode = meta["view"]
    load1 = round(os.getloadavg()[0], 2)
    start = perf_counter()
    sysmsg, dev, prompt = message(key, mode, ref, failed)
    answer = client.session(meta["model"], prompt, [], sysmsg, dev, disabled, max_calls=0)
    generated = perf_counter()
    grade = check(engine, key, mode, answer["reply"], ref)
    end = perf_counter()
    return dict(
        **meta,
        prompt=identity(dump([sysmsg, dev, prompt])),
        **answer,
        **grade,
        load1=load1,
        generation=round(generated - start, 6),
        gate=round(end - generated, 6),
        elapsed=round(end - start, 6),
    )


def walk(rows, consume=None):
    refs = references()
    i = 0
    for j, plan in enumerate(schedule(), 1):
        k = plan["task"]
        attempts = []
        for n, mode in enumerate([plan["arm"], "full"], 1):
            meta = dict(**plan, job=j, attempt=n, view=mode)
            failed = attempts[0] if attempts else None
            if i >= len(rows):
                require(consume is not None, "incomplete run")
                row = consume(meta, refs[k], failed)
            else:
                row = rows[i]
            require(meta.items() <= row.items(), "job order")
            require(
                row["prompt"] == identity(dump(message(k, mode, refs[k], failed))), "prompt drift"
            )
            usage(row)
            validate(row, refs[k])
            attempts.append(row)
            i += 1
            if not row["failed"]:
                break
        yield attempts
    require(i >= len(rows), "extra records")


def control_plan(groups):
    # At most one failure per issue and model. Use no held-out scores.
    seen = set()
    for group in groups:
        first = group[0]
        key = first["task"], first["model"]
        if len(group) == 2 and key not in seen and len(seen) < 12:
            seen.add(key)
            yield {
                k: v
                for k, v in group[1].items()
                if k in ("task", "model", "job", "pos", "arm", "attempt", "view")
            }


def records(path):
    return [load(line) for line in path.read_text().splitlines()]


def controls(groups, rows, consume=None):
    refs = references()
    plans = list(control_plan(groups))
    require(len(rows) <= len(plans), "extra control")
    for n, meta in enumerate(plans):
        k = meta["task"]
        if n >= len(rows):
            require(consume is not None, "missing control")
            row = consume(meta, refs[k], None)
        else:
            row = rows[n]
        require(meta.items() <= row.items(), "wrong control")
        require(row["prompt"] == identity(dump(message(k, "full", refs[k]))), "control prompt")
        usage(row)
        validate(row, refs[k])
        yield row


def live(root):
    engine = Engine()
    groups = None
    with connected() as client:
        for name in ("live", "controls"):
            path = root / (name + ".jsonl")
            done = records(path) if path.exists() else []
            with path.open("a") as f:

                def add(meta, ref, first, name=name):
                    r = request(client, engine, meta, ref, first)
                    print(dump(r), file=f, flush=True)
                    print(
                        name,
                        r["job"],
                        r["attempt"],
                        r["task"],
                        r["model"],
                        r["view"],
                        r["status"],
                        r["failed"],
                        r["elapsed"],
                        flush=True,
                    )
                    return r

                if groups is None:
                    groups = list(walk(done, add))
                else:
                    list(controls(groups, done, add))


def grade(root, recheck=False):
    groups = list(walk(records(root / "live.jsonl")))
    side = list(controls(groups, records(root / "controls.jsonl")))
    rows = [r for g in groups for r in g] + side
    refs = references()
    path = root / ("rechecked.jsonl" if recheck else "grades.jsonl")
    prior = records(path) if path.exists() else []
    require(len(prior) <= len(rows), "excess grades")
    for i, old in enumerate(prior):
        row = rows[i]
        require(old["record"] == identity(dump(row)), "grade binding")
        validate(row | old, refs[row["task"]], True)
    if len(prior) == len(rows):
        return
    workers = int(os.getenv("GLYPHWIRE_GRADE_WORKERS", "3"))
    require(1 <= workers <= 3, "use one to three grading workers")
    engine = Engine()

    def evaluate(row):
        # Only the compiled interpreter is shared. The guest allocates per-call state.
        parts = (engine, row["task"], row["view"], row["reply"], refs[row["task"]])
        if recheck:
            require(check(*parts).items() <= row.items(), "live mismatch")
        return dict(record=identity(dump(row)), **check(*parts, hidden=True))

    with path.open("a") as f, ThreadPoolExecutor(max_workers=workers) as pool:
        for i, grade in enumerate(pool.map(evaluate, rows[len(prior) :]), len(prior)):
            print(dump(grade), file=f, flush=True)
            if i % 12 == 0 or i + 1 == len(rows):
                print(i + 1, len(rows), flush=True)


if __name__ == "__main__":
    action, folder = sys.argv[1:]
    root = Path(folder)
    root.mkdir(parents=True, exist_ok=True)
    if action == "live":
        live(root)
    elif action in ("grade", "recheck"):
        grade(root, action == "recheck")
    else:
        raise SystemExit("expected live, grade or recheck and output folder")
