"""Late, restricted follow-up. The operation is already selected by the caller."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from glyphwire._json import dump, load

from ..evidence.client import connected
from ..shape24.report import compare
from .report import breakdown, records, score
from .study import MODELS, SYSTEM, guard, identity, jobs, path, require, rows

DEV = 'Only JSON ["variable",...]. The host changes int to (int, float) in each named isinstance guard.'


def schedule(m):
    for meta, _, p in reversed([v for v in jobs(m) if v[0]["arm"] == "name"]):
        yield meta | dict(arm="operation", binding=identity(dump([SYSTEM, DEV, p]))), p


def live(root):
    def stream(m):
        done = rows(root, m)
        with connected() as c:
            for i, (meta, p) in enumerate(schedule(m)):
                if i < len(done):
                    require(meta.items() <= done[i].items(), "prefix")
                    continue
                r = c.session(MODELS[m], p, [], SYSTEM, DEV, None, max_calls=0)
                with path(root, m).open("a") as f:
                    print(dump(meta | r), file=f)
                print(m, i + 1, meta["task"], flush=True)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(stream, range(2)))


def expand(raw):
    try:
        names = load(raw)
    except ValueError:
        return "[]"
    if type(names) is not list or not all(type(n) is str for n in names):
        return "[]"
    return dump([[n, guard(n, True)] for n in names])


def op_records(root):
    for m in range(2):
        for (meta, _), r in zip(schedule(m), rows(root / "operation", m), strict=True):
            require(
                meta.items() <= r.items()
                and len(r["steps"]) == 1
                and not r["calls"]
                and r["seconds"] > 0
                and r["output"] > 0,
                "trace",
            )
            a, b = r["steps"][0]
            require(a > 0 and 0 <= b <= a, "input")
            yield r


def assess(r, shift=False):
    d = score(r | dict(arm="name", reply=expand(r["reply"])), shift)
    return r | dict(status=d["status"], passed=d["passed"])


def analyze(root):
    data = list(op_records(root))
    group = list(map(assess, data))
    return dict(
        current=breakdown(group),
        shifted=breakdown([assess(r, True) for r in data]),
        comparisons={
            a: compare([score(r) for r in records(root) if r["arm"] == a], group)
            for a in ("line", "name")
        },
    )


if __name__ == "__main__":
    live(Path(sys.argv[1]))
