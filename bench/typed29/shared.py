"""Extra live contrast on all five sites that share a physical line."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..shape24.report import compare
from . import labels
from .fixtures import OUT
from .report import instrument, stats, verify_step
from .study import (
    DEV,
    MODELS,
    SYSTEM,
    TASKS,
    candidates,
    connected,
    dump,
    identity,
    path,
    require,
    resolve,
    rows,
)

PROBES = [
    ("random", 4, "the floating-point check on the starting endpoint"),
    ("random", 5, "the floating-point check on the stopping endpoint"),
    *[
        ("_parse_extended_color", n, "the tuple check for the " + color + " channel")
        for n, color in enumerate(("red", "green", "blue"), 3)
    ],
]


def jobs(m):
    for i, (k, n, hint) in enumerate(PROBES):
        t = TASKS[k]
        for arm in ("id", "typed")[:: 1 if (i + m) % 2 == 0 else -1]:
            dev = labels.FORMATS["id"] if arm == "id" else DEV["typed"]
            p = "Trace " + hint + ".\n" + (labels.render(t, arm) if arm == "id" else t["source"])
            yield (
                dict(
                    task=k + "/" + str(n),
                    model=MODELS[m],
                    arm=arm,
                    binding=identity(dump([SYSTEM, dev, p])),
                ),
                dev,
                p,
            )


def live(root):
    def stream(m):
        done = rows(root, m)
        with connected() as c:
            for i, (meta, dev, p) in enumerate(jobs(m)):
                if i < len(done):
                    require(meta.items() <= done[i].items(), "prefix")
                    continue
                r = c.session(MODELS[m], p, [], SYSTEM, dev, None, max_calls=0)
                with path(root, m).open("a") as f:
                    print(dump(meta | r), file=f)
                print(m, i + 1, meta["task"], meta["arm"], flush=True)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(stream, range(2)))


def analyze(root=OUT / "shared"):
    by = {"id": [], "typed": []}
    for m in range(2):
        for (meta, _, _), r in zip(jobs(m), rows(root, m), strict=True):
            require(meta.items() <= r.items() and "continuation" not in r, "binding")
            verify_step(r)
            k, n = r["task"].split("/")
            t = TASKS[k]
            target = candidates(t)[int(n) - 1]
            require(len(resolve(t, "line", dump(target["line"]))) > 1, "shared")
            a = r["arm"]
            hits = (labels.select if a == "id" else resolve)(t, a, r["reply"])
            ok = len(hits) == 1 and instrument(t, hits[0]) == instrument(t, target)
            by[a].append(
                r
                | dict(
                    passed=ok,
                    first=ok,
                    first_tokens=r["steps"][0][0] + r["output"],
                    retry=False,
                    status="correct" if ok else "miss",
                )
            )
    return dict(id=stats(by["id"]), typed=stats(by["typed"]), pair=compare(by["typed"], by["id"]))


if __name__ == "__main__":
    live(Path(sys.argv[1]))
