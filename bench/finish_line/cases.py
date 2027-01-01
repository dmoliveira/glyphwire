"""Twelve single-token regressions in unmodified project functions, in memory only."""

import importlib
import inspect
from dataclasses import dataclass
from functools import lru_cache
from io import StringIO
from tokenize import NAME, OP, generate_tokens

from glyphwire._json import dump

# The complete operator menu is shared by every task. A model sees the broken
# function, never the seed location or the original. No model text is compiled.
OPS = (("==", "!=", "<", "<=", ">", ">="), ("and", "or"), ("all", "any"), ("max", "min"))
BUGS = {
    "_columns": (
        "records",
        "len(set(columns)) != len(columns)",
        "!=",
        "==",
        "Require distinct column names. Keep other validations.",
    ),
    "_factor": (
        "factor",
        "if text != literal",
        "!=",
        "==",
        "For sparse columns keep only the exceptions to the most frequent value.",
    ),
    "_parts": (
        "fields",
        "any(not NAME.fullmatch",
        "any",
        "all",
        "Every component of a dotted path must be a valid field name.",
    ),
    "lookup": (
        "lookup",
        "if row[key] == wanted",
        "==",
        "!=",
        "Return the ID of the unique exact match, None if absent. Reject duplicates.",
    ),
    "margins": (
        "calibration",
        "max(v for j",
        "max",
        "min",
        "Each margin is the strongest other score minus that label's score.",
    ),
    "one_token_ids": (
        "vocabulary",
        "all(count(",
        "all",
        "any",
        "An ID must fit one token under every supplied tokenizer.",
    ),
    "_number": (
        "rowwise",
        "int(s) <= limit",
        "<=",
        "<",
        "Accept canonical nonnegative decimal counts up to and including the limit.",
    ),
    "_valid_value": (
        "reply",
        "value == sorted",
        "==",
        "!=",
        "A list of IDs must be sorted and contain no duplicates.",
    ),
    "fields": (
        "fields",
        "all(dump(v) == literal",
        "all",
        "any",
        "Share a column only if every JSON spelling matches its first value.",
    ),
    "bind": (
        "vocabulary",
        "index >= len",
        ">=",
        ">",
        "Report insufficient handles with ValueError, before indexing.",
    ),
    "pattern": (
        "factor",
        "len(set(field)) == 1",
        "==",
        "!=",
        "Put a placeholder at each varying position and keep constant words literal.",
    ),
    "labelled": (
        "labels",
        "len(runs) != n",
        "!=",
        "==",
        "Use repeat mode only if there are adjacent identical records.",
    ),
}
# Disjoint functions across the initial tasks, including four two-file repairs.
SINGLE = ("_columns", "_parts", "_number", "margins")
PAIRS = (
    ("_factor", "lookup"),
    ("one_token_ids", "_valid_value"),
    ("fields", "bind"),
    ("pattern", "labelled"),
)
TASKS = {"+".join(group): group for group in (*((s,) for s in SINGLE), *PAIRS)}


@dataclass(frozen=True)
class Source:
    path: str
    start: int
    text: str
    original: str
    fn: object
    broken: object
    choices: dict
    fix: tuple


@lru_cache(None)
def source(name):
    module, anchor, clean, bad, _ = BUGS[name]
    fn = getattr(importlib.import_module("glyphwire." + module), name)
    lines, start = inspect.getsourcelines(fn)
    original = "".join(lines)
    if original.count(anchor) != 1 or anchor.count(clean) != 1:
        raise ValueError("seed drift")
    text = original.replace(anchor, anchor.replace(clean, bad))
    lines = text.splitlines(keepends=True)

    def build(body):
        env = dict(fn.__globals__)
        exec(compile(body, "<fixture:" + name + ">", "exec"), env)
        return env[name]

    choices = {}
    repairs = []
    for item in generate_tokens(StringIO(text).readline):
        if item.type not in (NAME, OP):
            continue
        token = item.string
        group = next((g for g in OPS if token in g), ())
        i, col = item.start
        for new in group:
            if new == token:
                continue
            edit = (start + i - 1, token, new)
            row = lines[i - 1]
            candidate = lines.copy()
            candidate[i - 1] = row[:col] + new + row[item.end[1] :]
            patched = "".join(candidate)
            # Ambiguous occurrences on the same line do not have an address.
            if edit in choices:
                choices[edit] = None
            else:
                choices[edit] = (build(patched), patched)
            if patched == original:
                repairs.append(edit)
    if len(repairs) != 1 or not choices[repairs[0]]:
        raise ValueError("ambiguous fix")
    return Source(
        "glyphwire/" + module + ".py",
        start,
        text,
        original,
        fn,
        build(text),
        {k: v for k, v in choices.items() if v},
        repairs[0],
    )


def cases(name, hidden):
    # Descriptors go to the agent only for failing public assertions. They are
    # independent of the edited source and of the chosen diagnostic format.
    for n in range(9, 25) if hidden else range(1, 7):
        a, b, c = f"p{n}", f"q{n}", f"r{n}"
        if name == "_columns":
            yield [a, b, c], ([a, b, c],)
            yield [a, b, a], ([a, b, a],)
        if name == "_factor":
            ids = [str(i) for i in range(24)]
            values = [a] * 24
            values[n % 24] = b
            yield f"24 rows, {b} at ID {n % 24}, others {a}", (ids, values, len)
            yield f"constant {a}", (ids, [a] * 24, len)
        if name == "_parts":
            for key in (a + ".!" + b, b + "." + a, a + ".." + b if hidden else a + ".7"):
                yield key, (key,)
        if name == "lookup":
            rows = [{"id": a, "n": n}, {"id": b, "n": 0}, {"id": c, "n": -n}]
            for v in (n, n + 1, 0) if hidden else (n, n + 1):
                yield f"{a}={n},{b}=0,{c}={-n}, find {v}", (rows, {"n": v})
        if name == "margins":
            scores = {a: n / 100, b: 0.3, c: (70 - n) / 100}
            yield scores, (scores,)
            yield [a, b], ({a: 0.4, b: 0.6},)
        if name == "one_token_ids":

            def count(s, offset=n):
                return 1 if (ord(s[-1]) + offset) % 3 else 2

            yield (
                f"read, reject residue {(-n) % 3} mod 3 in second counter, case {n}",
                ("read", lambda s: 1, count),
            )
            yield f"search, both agree {n}", ("search", count, count)
        if name == "_number":
            for v in (n, n - 1, n + 1):
                yield [str(v), n], (str(v), n)
        if name == "_valid_value":
            for v in ([n, n + 1], [n + 1, n], [n, n], [a, b] if hidden else [n]):
                yield v, (v,)
        if name == "fields":
            for first in (True, a):
                rows = [{"key": a, "var": v} for v in (first, first, 1 if first is True else b)]
                yield rows, (rows,)
            yield f"all constant {n}", ([{"key": a}] * 3,)
        if name == "bind":
            items = [a, b, c] if not hidden else [a, b, c, str(n)]
            yield f"{items} with AB", (items, "AB")
            yield f"{items} with ABCD", (items, "ABCD")
        if name == "pattern":
            s = f"event {a} {c}\nevent {b} {c}\n"
            yield s, (s,)
            yield f"constant {a}", (f"{a}\n{a}\n",)
        if name == "labelled":
            for s in (f"k={a}\nk={b}\n", f"k={a}\nk={a}\nk={b}\n"):
                yield s, (s,)


def invoke(fn, args):
    try:
        return ("return", dump(fn(*args)))
    except Exception as exc:
        return ("raise", type(exc).__name__)


def check(name, fn, hidden):
    ref = source(name).fn
    failures = []
    total = 0
    for case, args in cases(name, hidden):
        total += 1
        want = invoke(ref, args)
        got = invoke(fn, args)
        if want != got:
            # A standard equality assertion, or exact exception type. Summarize
            # large unequal values identically on both sides of the experiment.
            def display(result):
                if result[0] == "raise":
                    return result[1]
                return result[1] if len(result[1]) <= 12 else "value"

            expected, actual = display(want), display(got)
            if expected == actual:
                expected, actual = "reference", "different"
            failures.append([name, expected, actual, case])
    return total, failures
