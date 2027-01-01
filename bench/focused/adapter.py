"""Optional adapter for trusted host snapshots. Never opens a supplied path."""

import argparse
import ast
import json
import re
import sys
from hashlib import sha256

from .study import TASKS, Project, focus, span


def revision(files):
    """Bind the diagnostic to both the caller and allowed dependency text."""
    return sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def attach(result, files, version, location):
    """Preserve existing evidence on every miss. Use a current two-file snapshot."""
    if not isinstance(result, dict) or not isinstance(files, dict) or len(files) != 2:
        return result
    path = result.get("path")
    if (
        not isinstance(path, str)
        or path not in files
        or result.get("kind") != "keyword"
        or result.get("passed") is not False
    ):
        return result
    if "call" in result or "keyword_only" in result:
        return result
    if any(
        not isinstance(p, str)
        or not re.fullmatch(r"[A-Za-z_]\w*/[A-Za-z_]\w*\.py", p)
        or not isinstance(s, str)
        or len(s) > 120000
        for p, s in files.items()
    ):
        return result
    if (
        not isinstance(location, (list, tuple))
        or len(location) != 4
        or not all(type(i) is int and i >= 0 for i in location)
        or result.get("line") != location[0]
    ):
        return result
    if revision(files) != version:
        return result
    try:
        found = focus(files, path, tuple(location))
    except (ValueError, SyntaxError, RecursionError, UnicodeError):
        return result
    if not found:
        return result
    text, _, _, keys = found
    return result | dict(call=text, keyword_only=" ".join(keys))


def example(task):
    ws = Project(task, "keys")
    path = ws.target
    line = ws.lines[path]
    (node,) = [
        n
        for n in ast.walk(ast.parse(ws.files[path]))
        if isinstance(n, ast.Call) and n.lineno == line and n.keywords
    ]
    loc = span(node)
    target = focus(ws.files, path, loc)[1]
    files = {p: ws.files[p] for p in (path, target)}
    return dict(
        result=dict(path=path, kind="keyword", passed=False, line=line),
        files=files,
        version=revision(files),
        location=loc,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--example", choices=TASKS)
    args = parser.parse_args()
    if args.example:
        packet = example(args.example)
    else:
        raw = sys.stdin.buffer.read(512001)
        if len(raw) > 512000:
            parser.error("Packet exceeds 512000 bytes")
        packet = json.loads(raw)
    print(json.dumps(attach(**packet)))
