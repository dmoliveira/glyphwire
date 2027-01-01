"""Stage each distinct candidate in WASI. Raw model text is never executed on the host."""

import math
import sys
from pathlib import Path
from time import monotonic, sleep

from glyphwire._json import dump, load

from ..checked_edits import guest
from ..checked_edits.trial import references
from ..fallback.ledger import require
from ..routing23 import joint
from .study import CONTROLS, MODELS, OUT, compact_jobs, identity, jobs, parse, rows


def verify(r, meta):
    require(meta.items() <= r.items(), "schedule")
    require(
        r["calls"] == 0
        and isinstance(r["reply"], str)
        and r["steps"]
        and all(type(a) is type(b) is int and a > 0 and 0 <= b <= a for a, b in r["steps"]),
        "steps",
    )
    require(
        type(r["output"]) is int
        and r["output"] > 0
        and math.isfinite(r["seconds"])
        and r["seconds"] > 0,
        "usage",
    )


def grade(root, watch=False, plan_fn=jobs):
    refs = references()
    joint.fixture()
    # Both graders can share a read-only runtime prepared by Study 20.
    from zipfile import ZipFile

    from ..fallback.prepare import CHECKSUM, WORK, sha

    archive = WORK / "wasi.zip"
    require(sha(archive.read_bytes()) == CHECKSUM, "interpreter archive")
    with ZipFile(archive) as z:
        for item in z.infolist():
            if not item.is_dir():
                require(
                    (WORK / "wasm" / item.filename).read_bytes() == z.read(item), "runtime drift"
                )
    engine = joint.Engine()
    cache = {}
    schedule = [list(plan_fn(m)) for m in range(len(MODELS))]
    counts = [0, 0]
    deadline = monotonic() + 1800

    def execute(k, bodies):
        key = identity(dump([k, bodies]))
        if key not in cache:
            try:
                if k in CONTROLS:
                    obs = joint.run(engine, bodies, joint.KEYS)
                else:
                    obs = guest.Engine.run(engine, k, bodies[k], refs[k]["cases"])
            except (ValueError, SyntaxError):
                obs = None
            cache[key] = obs
        return cache[key]

    outputs = [[], []]
    while True:
        for m, plan in enumerate(schedule):
            existing = rows(root, m)
            require(counts[m] <= len(existing) <= len(plan), "count")
            for i in range(counts[m], len(existing)):
                r = existing[i]
                verify(r, plan[i][0])
                status, bodies = parse(r)
                observations = {}
                if bodies:
                    if r["task"] in CONTROLS:
                        observations[r["task"]] = execute(r["task"], bodies)
                    else:
                        for k in r["task"].split(","):
                            observations[k] = execute(k, {k: bodies[k]})
                outputs[m].append(
                    dict(record=identity(dump(r)), status=status, observed=observations)
                )
                counts[m] += 1
                if sum(counts) % 10 == 0:
                    print("graded", counts, "distinct guests", len(cache), flush=True)
        if counts == list(map(len, schedule)):
            break
        require(watch and monotonic() < deadline, "incomplete inference")
        sleep(4)
    (root / "grades.json").write_text(dump(outputs) + "\n")


def scored(root=OUT, plan_fn=jobs):
    refs = references()
    controls = joint.fixtures(joint.OUT)["checks"]
    grades = load((root / "grades.json").read_text())
    for m, group in zip(range(len(MODELS)), grades, strict=True):
        for r, (meta, *_), g in zip(rows(root, m), plan_fn(m), group, strict=True):
            verify(r, meta)
            status, bodies = parse(r)
            require(g["record"] == identity(dump(r)) and status == g["status"], "grade binding")
            obs = g["observed"]
            k = r["task"]
            keys = [k] if k in CONTROLS else k.split(",")
            require(set(obs) == (set(keys) if bodies else set()), "observation keys")
            misses = {}
            for key, values in obs.items():
                if values is None:
                    status = "guest"
                    continue
                expected = controls[key] if key in CONTROLS else refs[key]["fixed"]
                require(
                    isinstance(values, list)
                    and all(
                        isinstance(v, list)
                        and len(v) == 2
                        and v[0] in ("raise", "return")
                        and isinstance(v[1], str)
                        for v in values
                    ),
                    "observation",
                )
                errors = [
                    i for i, (a, b) in enumerate(zip(values, expected, strict=True)) if a != b
                ]
                if errors:
                    misses[key] = errors
            if status == "valid" and misses:
                status = "behavior"
            yield r | dict(status=status, passed=status == "valid", misses=misses)


if __name__ == "__main__":
    grade(
        Path(sys.argv[1]), "--watch" in sys.argv, compact_jobs if "--compact" in sys.argv else jobs
    )
