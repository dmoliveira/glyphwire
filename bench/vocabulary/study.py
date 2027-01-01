"""Read-only call-site audits over checksum-pinned Python source."""

import ast
import sys
from collections import defaultdict
from functools import cache
from itertools import permutations
from pathlib import Path
from random import Random
from time import perf_counter

from glyphwire._json import dump, load

from ..agents.study import digest
from ..dispatch.study import PACKAGES, snapshot
from ..evidence.client import MODELS, connected
from .codec import choose, costs, encodings, grouped, render

ARMS = ("plain", "adaptive", "grouped")
OUT = Path("results/vocabulary")


@cache
def corpus():
    sites = defaultdict(list)
    for path, text in sorted(snapshot().items()):
        for call in ast.walk(ast.parse(text)):
            if isinstance(call, ast.Call):
                name = ast.unparse(call.func)
                if all(p.isidentifier() for p in name.split(".")) and not any(
                    isinstance(a, ast.Starred) for a in call.args
                ):
                    sites[path.split("/")[0], name].append(
                        (path, call.lineno, call.col_offset, len(call.args))
                    )
    return sites


def packet(task):
    pkg, bucket = task.split("/")
    pool = corpus()
    candidates = [n for p, n in pool if p == pkg and len(pool[p, n]) >= 3]
    ranked = sorted(candidates, key=lambda n: (-min(len(pool[pkg, n]), 12) * (costs(n)[0] - 1), n))
    names = ranked[:4]
    rng = Random(task)
    entries = []
    for n in names:
        items = sorted(pool[pkg, n])
        entries.extend((n, item) for item in items[: 1 if bucket == "once" else 12])
    rng.shuffle(entries)
    rng.shuffle(names)
    rows = [[i, n, s[3]] for i, (n, s) in enumerate(entries, 1)]
    targets = names[:3]
    expected = [
        min(
            (i for i, (name, _) in enumerate(entries, 1) if name == n),
            key=lambda i: -entries[i - 1][1][3],
        )
        for n in targets
    ]
    return dict(
        targets=targets, rows=rows, locations=[s[:3] for _, s in entries], expected=expected
    )


def prompt(data, arm):
    t, r = data["targets"], data["rows"]
    if arm == "grouped":
        return grouped(t, r)
    return render(t, r, choose(t, r) if arm == "adaptive" else {})


def schedule():
    tasks = [p + "/" + b for p in PACKAGES for b in ("once", "repeat")]
    Random(1101).shuffle(tasks)
    orders = list(permutations(ARMS))
    for i, task in enumerate(tasks):
        for j, model in enumerate(MODELS[:: 1 if i % 2 == 0 else -1]):
            for arm in orders[(2 * i + j) % 6]:
                yield dict(task=task, model=model, arm=arm)


def exact(reply, data):
    try:
        return dump(load(reply)) == dump(data["expected"])
    except (ValueError, TypeError):
        return False


def main(path):
    plans = list(schedule())
    done = [load(s) for s in path.read_text().splitlines()] if path.exists() else []
    if len(done) > len(plans) or any(
        not p.items() <= r.items() for p, r in zip(plans, done, strict=False)
    ):
        raise ValueError("schedule")
    encodings()
    corpus()
    with connected() as client, path.open("a") as out:
        for i, plan in enumerate(plans[len(done) :], len(done) + 1):
            data = packet(plan["task"])
            start = perf_counter()
            text = prompt(data, plan["arm"])
            prep = perf_counter() - start
            result = client.session(
                plan["model"],
                text,
                [],
                "Answer the code audit using only supplied data.",
                "Follow the requested JSON format.",
                None,
                max_calls=0,
            )
            elapsed = perf_counter() - start
            row = dict(**plan, **result, prep=prep, elapsed=elapsed, hash=digest(text))
            print(dump(row), file=out, flush=True)
            print(i, plan, exact(row["reply"], data), round(elapsed, 2), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
