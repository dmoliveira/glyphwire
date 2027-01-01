"""Local, read-only preview for Study 21's short edit protocols."""

import argparse
import ast
import difflib
import re
import sys
from pathlib import Path

from glyphwire._json import check_text, dump, load

from ..fallback.checks import outside
from ..upstream.patches import apply_to, function, identity
from ..upstream.prepare import snippet
from .protocol import DEV, LITERAL, SYSTEM, literal


def prepare(text, symbol, mode="literal"):
    if mode not in ("literal", "trim"):
        raise ValueError("format")
    check_text(text)
    if (
        len(text.splitlines()) != len(text.split("\n")) - int(text.endswith("\n"))
        or "\r" in text
        or "\t" in text
    ):
        raise ValueError("expected LF source with spaces")
    if not symbol or any(not x.isidentifier() for x in symbol.split(".")):
        raise ValueError("symbol")
    s = snippet(text, symbol)
    if len(s["body"]) > 32768:
        raise ValueError("function size")
    fn = function(s["body"])
    if ast.get_docstring(fn) is not None:
        del fn.body[0]
    if not fn.body or fn.body[0].lineno == fn.lineno:
        raise ValueError("expected a multiline function")
    lines = s["body"].splitlines()
    hidden = set(s["omit"])
    visible = "\n".join(line for i, line in enumerate(lines, s["start"]) if i not in hidden)
    if ast.dump(fn) != ast.dump(function(visible)):
        raise ValueError("source changed")
    numbered = mode == "trim"
    if numbered:
        visible = "\n".join(
            f"{i}|{line}" for i, line in enumerate(lines, s["start"]) if i not in hidden
        )
    public = dict(
        binding=identity(dump(["study21-lines" if numbered else "study21", symbol, text])),
        system=SYSTEM,
        format=DEV if numbered else LITERAL,
        source=visible,
    )
    return public, s


def preview(text, symbol, binding, raw, mode="literal"):
    public, s = prepare(text, symbol, mode)
    if binding != public["binding"]:
        raise ValueError("stale source or different function")
    edits = load(raw)
    if type(edits) is not list or not 1 <= len(edits) <= 64:
        raise ValueError("shape")
    for pair in edits:
        if type(pair) is not list or len(pair) != 2 or type(pair[1]) is not str:
            raise ValueError("pair")
        if mode == "trim":
            i = pair[0]
            if type(i) is str and re.fullmatch("[1-9][0-9]{0,6}", i):
                i = pair[0] = int(i)
            if type(i) is not int or i in s["omit"]:
                raise ValueError("expected a visible body line")
        elif type(pair[0]) is not str:
            raise ValueError("anchor")
        if any(ch in pair[1] for ch in "\r\0\f\v\t"):
            raise ValueError("line")
    if sum(len(e[1]) for e in edits) > 16384:
        raise ValueError("size")
    changed = literal(s, edits) if mode == "literal" else apply_to(s, dump(edits))
    if len(changed) > 32768:
        raise ValueError("size")
    lines = text.split("\n")
    first = s["start"] - 1
    last = first + len(s["body"].splitlines())
    if "\n".join(lines[first:last]) != s["body"]:
        raise ValueError("location")
    lines[first:last] = changed.split("\n")
    updated = "\n".join(lines)
    compile(updated, "<preview>", "exec")
    if outside(text, symbol) != outside(updated, symbol):
        raise ValueError("scope")
    if updated == text:
        raise ValueError("no change")
    before, after = text.splitlines(), updated.splitlines()
    diff = "\n".join(
        difflib.unified_diff(before, after, fromfile="before", tofile="preview", lineterm="")
    )
    return dict(status="unexecuted preview", symbol=symbol, binding=binding, diff=diff)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file", type=Path)
    ap.add_argument("symbol")
    ap.add_argument(
        "--mode",
        choices=("literal", "trim"),
        default="literal",
        help="Exact text or trimmed numbered lines. Use the same mode twice.",
    )
    ap.add_argument("--expect", help="source binding from the first call, read reply JSON on stdin")
    args = ap.parse_args()
    try:
        if not args.file.is_file() or args.file.is_symlink():
            raise ValueError("expected a regular source file")
        with args.file.open("rb") as f:
            text = f.read(1048577).decode("utf-8")
        if args.expect is None:
            print(dump(prepare(text, args.symbol, args.mode)[0]))
        else:
            print(
                dump(
                    preview(
                        text,
                        args.symbol,
                        args.expect,
                        sys.stdin.buffer.read(1048577).decode("utf-8"),
                        args.mode,
                    )
                )
            )
    except (SyntaxError, ValueError, OverflowError, RecursionError, OSError) as exc:
        print(dump(dict(status="rejected", reason=str(exc)[:180])), file=sys.stderr)
        raise SystemExit(2) from None


if __name__ == "__main__":
    main()
