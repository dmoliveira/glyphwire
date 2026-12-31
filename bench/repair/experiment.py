"""Diagnose fixed source variants. No strings from model replies reach the compiler."""

import inspect
import io
import re
import tokenize
import unittest
from dataclasses import dataclass

from glyphwire._json import dump, load

from .tasks import tasks

FAMILIES = (("and", "or"), ("any", "all"), ("<", "<=", ">", ">=", "==", "!="))
FORMATS = ("log", "rows", "witnesses")


def mutations(text):
    """Enumerate edits to trusted source before the model sees it."""
    lines = text.splitlines(keepends=True)
    sites = []
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type not in (tokenize.NAME, tokenize.OP):
            continue
        group = next((g for g in FAMILIES if tok.string in g), None)
        start = sum(map(len, lines[: tok.start[0] - 1])) + tok.start[1]
        if group:
            sites.append((start, tok.string, group))
        elif tok.string == "not" and text.startswith("not in ", start):
            sites.append((start, "not in", ("in", "not in")))
    marked = text
    edits = {}
    for slot, (start, op, options) in reversed(list(enumerate(sites, 1))):
        end = start + len(op)
        marked = marked[:start] + f"«{slot}:{op}»" + marked[end:]
        for new in options:
            if op != new:
                edits[slot, new] = text[:start] + new + text[end:]
    return marked, edits


def outcome(fn, args):
    try:
        value = fn(*args)
    except (ValueError, TypeError, AttributeError, IndexError, KeyError) as err:
        return {"raises": type(err).__name__}
    return load(dump(value))


class Check(unittest.TestCase):
    def __init__(self, index, row):
        super().__init__()
        self.index = index
        self.row = row

    def __str__(self):
        args, want, got = self.row
        return f"test_{self.index} args={dump(args)} expected={dump(want)} actual={dump(got)}"

    def runTest(self):
        self.assertEqual(dump(self.row[2]), dump(self.row[1]))


def transcript(rows):
    stream = io.StringIO()
    suite = unittest.TestSuite(Check(i, row) for i, row in enumerate(rows))
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    if result.errors or len(result.failures) != sum(dump(b) != dump(c) for _, b, c in rows):
        raise ValueError("incorrect unittest evidence")
    text = stream.getvalue().replace(__file__, "experiment.py")
    return re.sub(r"(Ran \d+ tests in )\d+\.\d+s", r"\1<time>", text)


def rejected(candidates, rows):
    return [
        frozenset(key for key, fn in candidates.items() if dump(outcome(fn, args)) != dump(want))
        for args, want, _ in rows
    ]


def reduce_rows(candidates, rows):
    """Remove expensive examples only when every excluded candidate stays excluded."""
    by_row = rejected(candidates, rows)
    failures = {i for i, (_, want, got) in enumerate(rows) if dump(want) != dump(got)}
    target = frozenset().union(*by_row)
    keep = set(range(len(rows)))
    for i in sorted(keep, key=lambda i: len(dump(rows[i]).encode()), reverse=True):
        rest = keep - {i}
        if rest & failures and frozenset().union(*(by_row[j] for j in rest)) == target:
            keep = rest
    reduced = [rows[i] for i in sorted(keep)]
    if frozenset().union(*rejected(candidates, reduced)) != target:
        raise ValueError("changed public fit")
    return reduced


@dataclass
class Case:
    task: object
    prompt: str
    rows: list
    log: str
    edits: dict
    reference: tuple

    def present(self, arm):
        if arm == "log":
            return self.log
        if arm not in FORMATS:
            raise ValueError("unexpected tool format")

        def encode(rows):
            return dump({"columns": ["args", "expected", "actual"], "tests": rows})

        full = encode(self.rows)
        if arm == "rows":
            return full
        small = encode(reduce_rows(self.edits, self.rows))
        return small if len(small.encode()) < len(full.encode()) else full

    def fits(self):
        return set(self.edits) - frozenset().union(*rejected(self.edits, self.rows))


def prepare(task):
    original = inspect.getsource(task.target)
    if original.count(task.before) != 1:
        raise ValueError("mutation no longer matches")
    if set(map(dump, task.hidden)) & set(map(dump, task.visible)):
        raise ValueError("withheld input shown")
    broken = original.replace(task.before, task.after)
    marked, variants = mutations(broken)
    (reference,) = [k for k, v in variants.items() if v == original]

    def build(text):
        namespace = task.target.__globals__.copy()
        exec(compile(text, "<fixed-variant>", "exec"), namespace)
        return namespace[task.target.__name__]

    current = build(broken)
    edits = {k: build(v) for k, v in variants.items()}
    rows = [[args, outcome(task.target, args), outcome(current, args)] for args in task.visible]
    if not any(dump(want) != dump(got) for _, want, got in rows):
        raise ValueError("no failing example")
    prompt = (
        "Call review once for Python test results. Repair exactly one marked token. "
        "«number:token» identifies its slot, not Python syntax. Replace within one family: "
        'and/or, any/all, in/not in, or < <= > >= == !=. Return only [slot_number,"new token"] as JSON. '
        "No prose. " + task.context + "\n" + marked
    )
    return Case(task, prompt, rows, transcript(rows), edits, reference)


def fixtures():
    return {task.target.__name__: prepare(task) for task in tasks()}
