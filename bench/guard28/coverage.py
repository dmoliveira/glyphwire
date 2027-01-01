"""Static context only. Count simple subjects in distinct pinned Python file versions."""

import ast
import json
import sys
import tokenize
from collections import Counter

from ..fallback.cases import SITES, TASKS, WORK
from ..fallback.guest import validate
from ..fallback.protocol import PINS
from .report import ORIGINAL
from .study import OUT, require


def body(node):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
        return
    yield node
    for child in ast.iter_child_nodes(node):
        yield from body(child)


def census(text):
    counts = Counter(files=1)
    lines = text.splitlines()
    for f in ast.walk(ast.parse(text)):
        if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        counts["functions"] += 1
        sites = [
            v
            for stmt in f.body
            for v in body(stmt)
            if isinstance(v, ast.Call)
            and isinstance(v.func, ast.Name)
            and v.func.id == "isinstance"
            and len(v.args) == 2
            and not v.keywords
        ]
        counts["calls"] += len(sites)
        simple = [v for v in sites if isinstance(v.args[0], ast.Name)]
        counts["simple"] += len(simple)
        subjects = Counter(v.args[0].id for v in simple)
        counts["unique"] += sum(n == 1 for n in subjects.values())
        typed = Counter((v.args[0].id, ast.dump(v.args[1])) for v in simple)
        counts["typed_unique"] += sum(n == 1 for n in typed.values())
        counts["int_unique"] += sum(
            n == 1 and key[1] == ast.dump(ast.Name(id="int", ctx=ast.Load()))
            for key, n in typed.items()
        )
        counts["int"] += sum(
            isinstance(v.args[1], ast.Name) and v.args[1].id == "int" for v in simple
        )
        counts["exact"] += sum(bool(ORIGINAL.fullmatch(lines[v.lineno - 1])) for v in simple)
    return counts


def collect():
    seen = set()
    stats = {k: Counter() for k in SITES}
    for k, pin in PINS.items():
        root = WORK / "base" / k
        validate(root, pin["base"])
        repo = TASKS[k]["repo"]
        for rel, digest in pin["base"].items():
            key = (repo, rel, digest)
            if not rel.endswith(".py") or key in seen:
                continue
            seen.add(key)
            with tokenize.open(root / rel) as f:
                stats[repo].update(census(f.read()))
    total = Counter()
    for v in stats.values():
        total.update(v)
    return dict(total=total, projects=stats)


if __name__ == "__main__":
    result = collect()
    path = OUT / "coverage.json"
    if "--check" in sys.argv:
        require(json.loads(path.read_text()) == result, "coverage")
    else:
        path.write_text(json.dumps(result, indent=2) + "\n")
    print(result)
