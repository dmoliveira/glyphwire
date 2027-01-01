"""Parse and review model proposals without executing or importing the output."""

import ast
import difflib
import sys
from pathlib import Path

from glyphwire._json import load

from .prepare import sha
from .study import PINS, schedule


def dedent(text):
    # Some docstring continuations start at column zero inside class methods.
    prefix = text[: len(text) - len(text.lstrip(" \t"))]
    return "\n".join(s.removeprefix(prefix) for s in text.split("\n"))


def function(text):
    tree = ast.parse(dedent(text))
    if len(tree.body) != 1 or type(tree.body[0]) is not ast.FunctionDef:
        raise ValueError("scope")
    fn = tree.body[0]
    if fn.decorator_list:
        raise ValueError("signature")
    return fn


def identity(text):
    return sha(text.encode())


def apply(key, raw):
    return apply_to(PINS[key]["snippet"], raw)


def apply_to(s, raw):
    before = s["body"]
    lines = before.splitlines()
    start = s["start"]
    fn = function(before)
    first = fn.body[1 if ast.get_docstring(fn) is not None else 0].lineno + start - 1
    try:
        edits = load(raw)
    except ValueError:
        raise ValueError("json") from None
    if type(edits) is not list or not edits:
        raise ValueError("shape")
    seen = set()
    for e in edits:
        if type(e) is not list or len(e) != 2:
            raise ValueError("shape")
        i, text = e
        if type(i) is not int or i in seen or not first <= i < start + len(lines):
            raise ValueError("address")
        if type(text) is not str or any(c in text for c in "\r\0\f\v"):
            raise ValueError("line")
        seen.add(i)
        lines[i - start] = text if text else None
    result = "\n".join(v for v in lines if v is not None)
    try:
        candidate = function(result)
        compile(dedent(result), "<proposal>", "exec")
    except (SyntaxError, RecursionError, OverflowError):
        raise ValueError("syntax") from None
    if ast.get_docstring(fn) != ast.get_docstring(candidate):
        raise ValueError("docstring")
    fn.body = candidate.body = []
    if ast.dump(fn) != ast.dump(candidate):
        raise ValueError("signature")
    return result


def inspect(key, raw):
    try:
        output = apply(key, raw)
    except ValueError as e:
        return dict(status=str(e), patch=None)
    return dict(status="valid", patch=identity(output))


def review(path, first=0, repeat=False):
    printed = set()
    for i, (p, line) in enumerate(
        zip(schedule(repeat), path.read_text().splitlines(), strict=False)
    ):
        if i < first:
            continue
        record = load(line)
        if not p.items() <= record.items():
            raise ValueError("schedule")
        key = p["task"]
        result = inspect(key, record["reply"])
        token = result["patch"]
        if not token:
            print(i + 1, key, result["status"], ascii(record["reply"]))
        elif token not in printed:
            printed.add(token)
            output = apply(key, record["reply"])
            print(i + 1, key, token[:12])
            before = PINS[key]["snippet"]["body"]
            for diff in difflib.unified_diff(
                before.splitlines(), output.splitlines(), n=1, lineterm=""
            ):
                if diff.startswith(("+", "-")) and not diff.startswith(("+++", "---")):
                    print(ascii(diff))


if __name__ == "__main__":
    review(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 0, "--repeat" in sys.argv)
