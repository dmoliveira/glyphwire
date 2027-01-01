"""Replay static evidence or execute distinct function proposals inside CPython WASI."""

import sys
from pathlib import Path
from time import monotonic, sleep

from glyphwire._json import dump, load

from ..checked_edits.guest import PREFIX, RUN, Engine
from ..shape24.grade import verify
from .ambiguity import consistent_orders
from .cases import OUT, TASKS, require, source, tests
from .study import MODELS, identity, jobs, proposal, rows, short_jobs


def grade(root, watch=False, plan_fn=jobs):
    engine = Engine(prepared=True)
    cache = {}

    def execute(k, body):
        if body is None:
            return None
        if body not in cache:
            calls = [t["call"] for t in tests(k)]
            code = "\n".join([PREFIX, body, "queries=" + repr(calls), RUN])
            try:
                cache[body] = engine.run_code(code, calls)
            except ValueError:
                cache[body] = None
        return cache[body]

    base = {}
    for k in TASKS:
        base[k] = execute(k, source(k)["body"])
        require(base[k] == [v["before"] for v in tests(k)], "base " + k)
    print("Verified original behavior", len(base), flush=True)
    records = [[], []]
    plans = [list(plan_fn(m)) for m in range(2)]
    deadline = monotonic() + 1800
    while True:
        for m, plan in enumerate(plans):
            stream = rows(root, m)
            require(len(records[m]) <= len(stream) <= len(plan), "prefix")
            for i in range(len(records[m]), len(stream)):
                r = stream[i]
                verify(r, plan[i][0])
                status, body = proposal(r)
                records[m].append(
                    dict(
                        binding=identity(dump(r)), status=status, observed=execute(r["task"], body)
                    )
                )
                if (i + 1) % 12 == 0:
                    print(m, i + 1, len(cache), flush=True)
        if list(map(len, records)) == list(map(len, plans)):
            break
        require(watch and monotonic() < deadline, "missing session")
        sleep(3)
    (root / "grades.json").write_text(dump(dict(base=base, records=records)) + "\n")


def scored(root=OUT, plan_fn=jobs):
    data = load((root / "grades.json").read_text())
    require(data["base"] == {k: [v["before"] for v in tests(k)] for k in TASKS}, "oracle")
    for m, grades in zip(range(len(MODELS)), data["records"], strict=True):
        for (meta, _), r, g in zip(plan_fn(m), rows(root, m), grades, strict=True):
            verify(r, meta)
            state, body = proposal(r)
            require(g["binding"] == identity(dump(r)) and g["status"] == state, "grade")
            obs = g["observed"]
            require(body or obs is None, "invalid patch")
            probes = tests(r["task"])
            if obs is None:
                if body:
                    state = "guest"
                failed = list(range(len(probes)))
            else:
                require(
                    isinstance(obs, list)
                    and all(
                        isinstance(v, list)
                        and len(v) == 2
                        and v[0] in ("return", "raise")
                        and isinstance(v[1], str)
                        for v in obs
                    ),
                    "outcomes",
                )
                failed = [
                    i for i, (v, t) in enumerate(zip(obs, probes, strict=True)) if v != t["want"]
                ]
                if failed:
                    state = "behavior"
            yield r | dict(
                matched_orders=[
                    name
                    for name, v in consistent_orders(r["task"]).items()
                    if obs == [["return", text] for text in v["answers"]]
                ],
                passed=not failed,
                status=state,
                failed=failed,
                groups=sorted({probes[i]["group"] for i in failed}),
            )


if __name__ == "__main__":
    grade(Path(sys.argv[1]), "--watch" in sys.argv, short_jobs if "--short" in sys.argv else jobs)
