"""Fresh transfer pairs on the first Study 21 repair in each repository."""

import sys
from pathlib import Path
from time import monotonic, sleep

from glyphwire._json import dump, load

from ..checked_edits import protocol as history
from ..checked_edits.trial import references
from ..shape24.grade import verify
from .grade import Engine
from .report import compare
from .study import DEV, LEAN, MODELS, apply_to, connected, identity, path, require, rows


def keys():
    seen = set()
    for k, case in history.CASES.items():
        if case[0] not in seen:
            seen.add(case[0])
            yield k


def schedule(m):
    refs = history.read("reference")
    for i, k in enumerate(keys()):
        system, _, p = history.message(k, "trim", refs[k])
        for j in range(2):
            short = (i + m + j) % 2
            dev = LEAN if short else DEV
            yield (
                dict(
                    task=k,
                    model=MODELS[m],
                    arm="short" if short else "standard",
                    binding=identity(dump([system, dev, p])),
                ),
                system,
                dev,
                p,
            )


def live(root, m):
    done = rows(root, m)
    with connected() as c:
        for i, (meta, system, dev, p) in enumerate(schedule(m)):
            if i < len(done):
                verify(done[i], meta)
                continue
            r = c.session(meta["model"], p, [], system, dev, None, max_calls=0)
            with path(root, m).open("a") as out:
                print(dump(meta | r), file=out)
            print(i + 1, m, meta["task"], meta["arm"], r["seconds"], flush=True)


def parse(r):
    s = history.PINS[r["task"]]["before"]
    try:
        body = apply_to(s, r["reply"])
        require(not any(i in s["omit"] for i, _ in load(r["reply"])), "hidden")
        return "valid", body
    except ValueError as e:
        return str(e), None


def grade(root, watch=False):
    refs = references()
    engine = Engine(prepared=True)
    cache = {}
    records = [[], []]
    deadline = monotonic() + 1800
    plans = [list(schedule(m)) for m in range(2)]
    while True:
        for m, plan in enumerate(plans):
            stream = rows(root, m)
            require(len(records[m]) <= len(stream) <= len(plan), "length")
            for i in range(len(records[m]), len(stream)):
                r = stream[i]
                verify(r, plan[i][0])
                k = r["task"]
                status, body = parse(r)
                if (k, body) not in cache:
                    try:
                        cache[k, body] = engine.run(k, body, refs[k]["cases"]) if body else None
                    except ValueError:
                        cache[k, body] = None
                records[m].append(
                    dict(binding=identity(dump(r)), status=status, observed=cache[k, body])
                )
                if (i + 1) % 7 == 0:
                    print(m, i + 1, flush=True)
        if list(map(len, records)) == list(map(len, plans)):
            break
        require(watch and monotonic() < deadline, "incomplete")
        sleep(3)
    (root / "grades.json").write_text(dump(records) + "\n")


def scored(root):
    refs = references()
    for m, grades in zip(range(2), load((root / "grades.json").read_text()), strict=True):
        for (meta, *_), r, g in zip(schedule(m), rows(root, m), grades, strict=True):
            verify(r, meta)
            status, body = parse(r)
            require(g["binding"] == identity(dump(r)) and status == g["status"], "record")
            expected = refs[r["task"]]["fixed"]
            obs = g["observed"]
            require(
                obs is None
                or (
                    body
                    and isinstance(obs, list)
                    and all(
                        isinstance(x, list)
                        and len(x) == 2
                        and x[0] in ("raise", "return")
                        and isinstance(x[1], str)
                        for x in obs
                    )
                ),
                "outcome",
            )
            failed = [
                i
                for i, (x, y) in enumerate(
                    zip(expected, obs if obs is not None else [None] * len(expected), strict=True)
                )
                if x != y
            ]
            if body and failed:
                status = "behavior" if obs is not None else "guest"
            yield r | dict(
                status=status,
                passed=not failed,
                failed=failed,
                groups=[
                    g
                    for g, keep in [
                        ("local", any(i < 7 for i in failed)),
                        ("reserved", any(i >= 7 for i in failed)),
                    ]
                    if keep
                ],
                matched_orders=[],
            )


def report(root):
    from .report import totals as total

    rs = list(scored(root))
    a, b = [[r for r in rs if r["arm"] == arm] for arm in ("standard", "short")]
    return dict(standard=total(a), short=total(b), comparison=compare(a, b))


if __name__ == "__main__":
    root = Path(sys.argv[2])
    if sys.argv[1] == "live":
        live(root, int(sys.argv[3]))
    elif sys.argv[1] == "grade":
        grade(root, "--watch" in sys.argv)
    elif sys.argv[1] == "report":
        print(dump(report(root)))
