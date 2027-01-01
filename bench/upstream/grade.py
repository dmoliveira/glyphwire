"""Run independently reviewed function bodies in disposable public project copies."""

import ast
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire._json import dump, load

from .catalog import WORK, read
from .patches import apply, function, inspect
from .prepare import sha, snippet
from .study import PINS, schedule
from .suite import run


def program(key, output, root):
    p = PINS[key]
    rel = p["source"].removeprefix("src/")
    original = (root / rel).read_bytes()
    tests = (root / "test_public.py").read_bytes()
    fixed = (WORK / "fixed" / key / rel).read_bytes()
    if (sha(original), sha(tests), sha(fixed)) != (p["before"], p["tests"], p["after"]):
        raise ValueError("wrong fixture")
    clean = original.decode()
    s = p["snippet"]
    if clean.count(s["body"]) != 1 or snippet(clean, p["symbol"]) != s:
        raise ValueError("wrong address")
    patched = clean.replace(s["body"], output)

    # Compare the complete modules with only the edited function body removed.
    def outside(text):
        tree = node = ast.parse(text)
        for part in p["symbol"].split("."):
            (node,) = [
                n
                for n in node.body
                if getattr(n, "name", None) == part
                and isinstance(n, (ast.ClassDef, ast.FunctionDef))
            ]
        node.body = []
        return ast.dump(tree)

    if outside(patched) != outside(clean):
        raise ValueError("outside target")
    reference = snippet(fixed.decode(), p["symbol"])["body"]
    return rel, patched, ast.dump(function(output)) == ast.dump(function(reference))


def grade(p, record, approved):
    key = p["task"]
    parsed = inspect(key, record["reply"])
    out = dict(**p, **parsed, reply_hash=sha(record["reply"].encode()))
    if not parsed["patch"]:
        return dict(**out, seconds=None, tests=0, failed=None, upstream_ast=False)
    if parsed["patch"] not in approved:
        raise ValueError("review required " + parsed["patch"][:12])
    output = apply(key, record["reply"])
    root = WORK / "base" / key
    rel, text, matched = program(key, output, root)
    with TemporaryDirectory(dir=WORK, prefix="graded-") as tmp:
        directory = Path(tmp) / "project"
        shutil.copytree(
            root, directory, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache")
        )
        (directory / rel).write_text(text)
        row = run(directory, key)
    names = read("preflight")[key]["tests"]
    if row.pop("names") != names:
        raise ValueError("test drift")
    return dict(**out, **row, upstream_ast=matched)


def main(raw, path, limit=80, repeat=False):
    planned = list(schedule(repeat))[:limit]
    lines = raw.read_text().splitlines()[:limit]
    done = path.read_text().splitlines() if path.exists() else []
    if len(lines) != len(planned) or len(done) > len(lines):
        raise ValueError("incomplete input")
    approved = set(read("repeat-reviewed" if repeat else "reviewed"))
    with path.open("a") as stream:
        for i, (p, line) in enumerate(zip(planned, lines, strict=True)):
            record = load(line)
            if not p.items() <= record.items():
                raise ValueError("plan mismatch")
            if i < len(done):
                old = load(done[i])
                if not p.items() <= old.items() or old["reply_hash"] != sha(
                    record["reply"].encode()
                ):
                    raise ValueError("resume mismatch")
                continue
            row = grade(p, record, approved)
            print(dump(row), file=stream, flush=True)
            print(
                i + 1, p["task"], row["status"], row["tests"], len(row["failed"] or []), flush=True
            )


if __name__ == "__main__":
    main(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        int(sys.argv[3]) if len(sys.argv) > 3 else 80,
        "--repeat" in sys.argv,
    )
