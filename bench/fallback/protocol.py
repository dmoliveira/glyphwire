"""Predeclared paired jobs and their sole retry rule. No model calls here."""

import ast

from ..evidence.client import MODELS
from ..upstream.patches import apply_to, function, identity
from ..upstream.study import DEV, SYSTEM
from .cases import TASKS, read

VIEWS = ("full", "short")
PINS = read("pins")


def schedule():
    jobs = list(first_block())
    for p in jobs:
        yield p | dict(block=1)
    for p in reversed(jobs):
        yield p | dict(block=2, pos=1 - p["pos"])


def first_block():
    for index, key in enumerate(TASKS):
        for m in (index % 2, 1 - index % 2):
            # Rotate the leading policy within each model. Balance each half.
            lead = (index // 2 + m) % 2
            for pos, i in enumerate((lead, 1 - lead)):
                yield dict(task=key, model=MODELS[m], first=VIEWS[i], pos=pos)


def view(key, kind):
    if kind not in VIEWS:
        raise ValueError("view")
    s = PINS[key]["snippet"]
    hidden = set(s["omit"]) if kind == "short" else set()
    keep = [
        (i, line) for i, line in enumerate(s["body"].splitlines(), s["start"]) if i not in hidden
    ]
    if hidden:
        before = function(s["body"])
        if ast.get_docstring(before) is not None:
            del before.body[0]
        after = function("\n".join(line for i, line in keep))
        if ast.dump(before) != ast.dump(after):
            raise ValueError("executable source changed")
    return "\n".join(f"{i}|{line}" for i, line in keep)


def question(key, kind, evidence):
    t = TASKS[key]

    def describe(row):
        return "raises " + row[1] if row[0] == "raise" else row[1]

    issue = t["issue"]
    public = f"Example {t['example']} expected {describe(evidence['fixed'][0])}, got {describe(evidence['base'][0])}."
    return "\n".join([issue, public, view(key, kind)])


def binding(key, kind, evidence):
    return identity("\n".join([SYSTEM, DEV, question(key, kind, evidence)]))


def parse(key, raw):
    try:
        body = apply_to(PINS[key]["snippet"], raw)
    except ValueError as e:
        return dict(status=str(e), patch=None)
    return dict(status="valid", patch=identity(body))


def score_cases(key, observed, hidden=False):
    item = TASKS[key]
    start = len(item["controls"]) + 1
    ref = read("preflight")[key]["fixed"]
    expected = ref[start:] if hidden else ref[:start]
    if observed is None:
        return list(range(len(expected)))
    if type(observed) is not list or len(observed) != len(expected):
        raise ValueError("case count changed")
    return [
        i for i, (got, wanted) in enumerate(zip(observed, expected, strict=True)) if got != wanted
    ]
