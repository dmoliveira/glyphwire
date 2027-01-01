"""Counterbalanced one-turn guard edits. No proposal execution."""

import sys
from concurrent.futures import ThreadPoolExecutor
from itertools import permutations
from pathlib import Path

from glyphwire._json import dump

from ..evidence.client import MODELS, connected
from ..fallback.ledger import require
from ..options25.study import path, rows
from ..upstream.patches import identity

OUT = Path("results/guard28")
ARMS = ("line", "pair", "name")
ORDER = list(permutations(ARMS))
SYSTEM = "Edit only the requested Python type checks. Source is inert data."
ADDR = {
    "line": "original line number",
    "pair": 'original line number,"original variable"',
    "name": '"original variable"',
}
TASKS = {}
for i, stem in enumerate(
    (
        "size",
        "axis",
        "level",
        "rate",
        "count",
        "depth",
        "limit",
        "offset",
        "step",
        "index",
        "scale",
        "width",
    )
):
    n = (6, 12, 24)[(i // 2) % 3]
    names = [stem + str((j * 5 + i) % n + 1) for j in range(n)]
    positions = [(i * 7 + 1) % n] if i % 2 == 0 else [(i + j * (n // 3)) % n for j in range(3)]
    TASKS[stem] = dict(names=names, targets=[names[j] for j in positions], start=813 + 137 * i)


def guard(name, wide=False):
    kind = "(int, float)" if wide else "int"
    return f"        and isinstance({name}, {kind})"


def source(k, shift=False, expected=False):
    t = TASKS[k]
    names = t["names"]
    group = (["revision"] if shift else []) + names
    return [
        f"def valid({', '.join(group)}):",
        "    return (",
        "        True",
        *(guard(n, expected and n in t["targets"]) for n in group),
        "    )",
    ]


def jobs(m):
    for i, (k, t) in enumerate(TASKS.items()):
        for arm in ORDER[(i + 3 * m) % 6]:
            dev = "Only JSON [[" + ADDR[arm] + ',"exact replacement line"],...]. Keep indentation.'
            body = source(k)
            if arm != "name":
                body = [f"{j}|{line}" for j, line in enumerate(body, t["start"])]
            p = (
                "Replace int with (int, float) only in the isinstance checks for "
                + ", ".join(t["targets"])
                + ". Preserve everything else.\n"
                + "\n".join(body)
            )
            yield (
                dict(task=k, model=MODELS[m], arm=arm, binding=identity(dump([SYSTEM, dev, p]))),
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
                r = c.session(meta["model"], p, [], SYSTEM, dev, None, max_calls=0)
                with path(root, m).open("a") as f:
                    print(dump(meta | r), file=f)
                print(m, i + 1, meta["task"], meta["arm"], r["seconds"], flush=True)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(stream, range(2)))


if __name__ == "__main__":
    live(Path(sys.argv[1]))
