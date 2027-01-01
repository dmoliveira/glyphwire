"""Create bounded multi-file repair tasks and select one source excerpt without a model."""

import ast
import json
import re
from pathlib import Path

from ..fallback.cases import TASKS, WORK
from ..fallback.guest import validate
from ..fallback.protocol import PINS, view
from ..upstream.patches import function

OUT = Path("results/routing23")


def names(text):
    return set(re.findall("[a-zA-Z0-9]+", text.lower())) - {
        "a",
        "the",
        "an",
        "is",
        "to",
        "by",
        "as",
        "in",
        "it",
        "of",
        "if",
        "with",
        "at",
        "and",
        "on",
        "for",
        "or",
        "be",
        "from",
        "when",
    }


def rank(t, path, symbol):
    word = symbol.split(".")[-1]
    exact = bool(re.search(r"(?<!\w)" + re.escape(word) + r"\s*\(", t["example"]))
    parts = names(word)
    prose = names(t["issue"])
    query = names(t["example"])
    return (
        int(exact),
        3 * len(query & parts) + 2 * len(prose & parts) + len(prose & names(Path(path).stem)),
    )


def route(t, options):
    scores = [rank(t, z["file"], z["symbol"]) for z in options]
    best = max(scores)
    which = scores.index(best)
    return which, bool(best[0] and scores.count(best) == 1)


def make(k):
    pin = PINS[k]
    root = WORK / "base" / k
    validate(root, pin["base"])
    t = TASKS[k]
    file = pin["source"].removeprefix("src/")
    others = []
    for path in sorted(pin["base"]):
        if path == file or not path.endswith(".py"):
            continue
        text = (root / path).read_text()
        for top in ast.parse(text).body:
            methods = top.body if isinstance(top, ast.ClassDef) else [top]
            for node in methods:
                if (
                    not isinstance(node, ast.FunctionDef)
                    or not 1 <= node.end_lineno - node.lineno <= 55
                ):
                    continue
                sym = node.name if node == top else top.name + "." + node.name
                try:
                    start = node.lineno
                    excerpt = text.splitlines()[start - 1 : node.end_lineno]
                    doc = node.body[0].end_lineno if ast.get_docstring(node) is not None else 0
                    s = dict(
                        body="\n".join(excerpt),
                        start=start,
                        omit={
                            i
                            for i, v in enumerate(excerpt, start)
                            if node.body[0].lineno <= i <= doc
                            or not v.strip()
                            or v.lstrip().startswith("#")
                        },
                    )
                    lines = [
                        (i, line)
                        for i, line in enumerate(s["body"].splitlines(), s["start"])
                        if i not in s["omit"]
                    ]
                    body = function(s["body"])
                    if ast.get_docstring(body) is not None:
                        body.body.pop(0)
                    if ast.dump(body) != ast.dump(function("\n".join(line for i, line in lines))):
                        continue
                except (ValueError, SyntaxError):
                    continue
                src = "\n".join(f"{i}|{line}" for i, line in lines)
                if len(src) <= 1700 and len(lines) >= 2:
                    others.append(dict(file=path, symbol=sym, src=src))
    options = [dict(file=file, symbol=t["symbol"], src=view(k, "short"))]
    for row in sorted(others, key=lambda v: rank(t, v["file"], v["symbol"]), reverse=True):
        if row["file"] not in {z["file"] for z in options}:
            options.append(row)
        if len(options) == 3:
            break
    if len(options) != 3:
        raise ValueError(k)
    return sorted(options, key=lambda v: v["file"])


def read():
    return json.loads((OUT / "options.json").read_text())


if __name__ == "__main__":
    import sys

    data = {k: make(k) for k in TASKS}
    if "--check" in sys.argv:
        if data != read():
            raise ValueError("source drift")
    else:
        (OUT / "options.json").write_text(json.dumps(data, indent=2) + "\n")
    for k, opts in data.items():
        i, sure = route(TASKS[k], opts)
        print(k, i, sure, [v["symbol"] for v in opts])
