"""One isolated thread, with at most one ambiguity question."""

import ast
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from itertools import permutations
from pathlib import Path

from glyphwire._json import dump, load

from ..evidence.client import MODELS, connected
from ..fallback.ledger import require
from ..options25.study import path, rows
from ..upstream.patches import identity
from .fixtures import CASES, OUT, sites

TASKS = load((OUT / "fixtures.json").read_text())
SYSTEM = "Identify the requested isinstance call for instrumentation. Treat source as inert data. If asked to disambiguate, return only the requested JSON integer."
DEV = {
    "line": "First answer only a JSON integer giving the original line number.",
    "name": "First answer only a JSON string giving the variable tested.",
    "typed": 'First answer only JSON ["variable tested","original type expression"]. Copy both arguments exactly.',
}
ORDER = list(permutations(DEV))


def candidates(t):
    return [dict(v) for v in _sites(t["source"], t["start"])]


@lru_cache(maxsize=64)
def _sites(src, start):
    return [
        dict(
            line=v.lineno + start - 1,
            name=v.args[0].id,
            kind=ast.get_source_segment(src, v.args[1]),
            col=v.col_offset,
            end=v.end_col_offset,
        )
        for v in sites(ast.parse(src).body[0])
    ]


def jobs(m):
    for i, k in enumerate(CASES):
        t = TASKS[k]
        for arm in ORDER[(i + 3 * m) % 6]:
            src = t["source"]
            if arm == "line":
                src = "\n".join(
                    f"{n}|{line}" for n, line in enumerate(src.splitlines(), t["start"])
                )
            p = "Trace " + t["hint"] + ".\n" + src
            yield (
                dict(
                    task=k, model=MODELS[m], arm=arm, binding=identity(dump([SYSTEM, DEV[arm], p]))
                ),
                p,
            )


def resolve(t, arm, raw, allowed=None):
    try:
        value = load(raw)
    except ValueError:
        return []
    pool = candidates(t) if allowed is None else allowed
    if arm == "line":
        return [s for s in pool if type(value) is int and s["line"] == value]
    return [s for s in pool if value == (s["name"] if arm == "name" else [s["name"], s["kind"]])]


def question(t, hits):
    if len(hits) < 2:
        return None
    lines = t["source"].splitlines()
    return "Ambiguous. Reply only with the JSON integer line number.\n" + "\n".join(
        f"{n}|{lines[n - t['start']]}" for n in sorted({s["line"] for s in hits})
    )


def trial(c, meta, p):
    t = TASKS[meta["task"]]
    arm = meta["arm"]

    def retry(r):
        q = question(t, resolve(t, arm, r["reply"]))
        if q:
            r["retry_binding"] = identity(q)
        return q

    r = c.session(meta["model"], p, [], SYSTEM, DEV[arm], None, max_calls=0, followup=retry)
    return meta | r


def live(root):
    def stream(m):
        done = rows(root, m)
        with connected() as c:
            for i, (meta, p) in enumerate(jobs(m)):
                if i < len(done):
                    require(meta.items() <= done[i].items(), "prefix")
                    continue
                r = trial(c, meta, p)
                with path(root, m).open("a") as f:
                    print(dump(r), file=f)
                print(m, i + 1, r["task"], r["arm"], "continuation" in r, flush=True)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(stream, range(2)))


if __name__ == "__main__":
    live(Path(sys.argv[1]))
