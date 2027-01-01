"""Run both paths on each task. An abstention starts a fresh model thread."""

import ast
import sys
from pathlib import Path
from random import Random
from time import perf_counter

from glyphwire._json import dump, load

from ..dispatch.preview import locate
from ..dispatch.study import MODELS, POLICY, TASKS, snapshot
from ..focused.adapter import revision
from ..focused.preview import change
from ..focused.study import Project, collect, connected, digest, span
from .resolve import resolve

# Zero-based labels to mask, held constant across models and formats.
CASES = {
    "setup-one": (0,),
    "completion-one": (1,),
    "hints-one": (2,),
    "shards-required": (1,),
    "setup-two": (0, 2),
    "completion-two": (0, 1),
    "hints-two": (0, 2),
    "shards-optional": (0,),
}


def project(task, arm):
    base = task.split("-")[0]
    ws = Project(base, arm, tasks=TASKS, files=snapshot())
    path = ws.target
    text = ws.original[path]
    call = locate(text, ws.lines[path])
    for i in reversed(CASES[task]):
        text = change(text, call.keywords[i], f"slot{i + 1}")
    ws.files[path] = text
    return ws


def packet(ws):
    path = ws.target
    line = ws.lines[path]
    text = ws.files[path]
    c = locate(text, line)
    (module,) = [
        n.module
        for n in ast.parse(text).body
        if isinstance(n, ast.ImportFrom)
        and n.level == 1
        and any(a.name == c.func.id for a in n.names)
    ]
    target = path.split("/")[0] + "/" + module + ".py"
    files = {p: ws.files[p] for p in (path, target)}
    return dict(
        result=dict(operation="restore_labels", path=path, line=line, kind="keyword", passed=False),
        files=files,
        version=revision(files),
        location=span(c),
    )


def decision(ws):
    outcome = resolve(**packet(ws))
    if outcome is None:
        return None
    return dict(old=outcome["old"], new=outcome["new"], result=digest(outcome["restored"]))


def schedule():
    tasks = list(CASES)
    Random(809).shuffle(tasks)
    for i, t in enumerate(tasks):
        for m in MODELS[:: 1 if i % 2 else -1]:
            order = ("agent", "gate")
            if (CASES_INDEX[t] + MODELS.index(m)) % 2:
                order = order[::-1]
            for pos, policy in enumerate(order):
                yield dict(task=t, model=m, arm=POLICY[m], policy=policy, pos=pos)


CASES_INDEX = {t: i for i, t in enumerate(CASES)}


def main(path):
    plans = list(schedule())
    done = [load(line) for line in path.read_text().splitlines()] if path.exists() else []
    if len(done) > len(plans) or any(
        not p.items() <= r.items() for p, r in zip(plans, done, strict=False)
    ):
        raise ValueError("unexpected schedule")
    snapshot()
    with connected() as client, path.open("a") as stream:
        for i, plan in enumerate(plans[len(done) :], len(done) + 1):
            ws = project(plan["task"], plan["arm"])
            start = perf_counter()
            local = decision(ws) if plan["policy"] == "gate" else None
            if local is None:
                row = collect(client, plan, lambda task, arm, ws=ws: ws)
            else:
                row = dict(**plan, steps=[], output=0, calls=0, actions=[], seconds=0)
            row.update(elapsed=round(perf_counter() - start, 6), local=local)
            print(dump(row), file=stream, flush=True)
            print(i, plan, row["elapsed"], len(row["steps"]), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
