"""Collect isolated calls with alternating order and reuse identical inputs."""

import ast
import sys
from pathlib import Path
from time import perf_counter

from glyphwire._json import dump, load

from ..verification.residual import route
from ..verification.study import MODELS, connected, infer

SAMPLE = Path("runs/name-transfer/sample.json")
PATHS = ("full", "local")


def stress():
    pairs = [
        ("copy", "source", "destination"),
        ("move", "left", "right"),
        ("clip", "minimum", "maximum"),
        ("compare", "expected", "actual"),
        ("resize", "width", "height"),
        ("translate", "start", "end"),
        ("paint", "foreground", "background"),
        ("join", "prefix", "suffix"),
    ]
    rows = []
    for i, (fn, a, b) in enumerate(pairs, 1):
        value = a if i % 2 else "obj." + a
        masked = []
        for label in (a, b):
            tree = ast.parse(f"def {fn}(*, {a}=None, {b}=None): pass\n{fn}({label}={value})")
            kw = tree.body[1].value.keywords[0]
            kw.arg = "MISSING"
            masked.append(ast.dump(tree))
        if masked[0] != masked[1]:
            raise ValueError("different evidence")
        rows.append([str(i), fn + ".py", fn, [], sorted([a, b]), 2, len(fn) + 1, value, None])
    return rows


def plans(tasks):
    for i, (task, case) in enumerate(tasks.items()):
        rows = case["rows"]
        start = perf_counter()
        labels, rest = route(rows)
        routing = perf_counter() - start
        paths = PATHS[:: 1 if i % 2 == 0 else -1] if 0 < len(rest) < len(rows) else ("full",)
        calls = []
        for j, path in enumerate(paths):
            for model in MODELS[:: 1 if (i + j) % 2 == 0 else -1]:
                calls.append(
                    (dict(task=task, path=path, model=model), rows if path == "full" else rest)
                )
        yield task, labels, rest, routing, calls
    rows = stress()
    yield "stress", [], [], 0, [(dict(task="stress", path="full", model=m), rows) for m in MODELS]


def main(path):
    tasks = load(SAMPLE.read_text())["tasks"]
    done = [load(s) for s in path.read_text().splitlines()] if path.exists() else []
    i = 0
    with connected() as client, path.open("a") as f:
        for _, _, _, routing, calls in plans(tasks):
            for plan, rows in calls:
                if i < len(done):
                    if not plan.items() <= done[i].items():
                        raise ValueError("schedule drift")
                else:
                    result, _ = infer(client, plan["model"], rows)
                    print(dump(dict(**plan, call=result, routing=routing)), file=f, flush=True)
                    print(i + 1, plan, len(rows), flush=True)
                i += 1
    if i < len(done):
        raise ValueError("extra observations")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
