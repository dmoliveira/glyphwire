"""Bind a proposed edit to a pinned module. Only the WASI guest executes its code."""

import ast
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from ..upstream.patches import apply_to, identity
from .cases import TASKS, WORK
from .guest import validate
from .protocol import PINS, parse, score_cases


def outside(text, symbol):
    tree = node = ast.parse(text)
    for part in symbol.split("."):
        (node,) = [
            child
            for child in node.body
            if isinstance(child, (ast.ClassDef, ast.FunctionDef)) and child.name == part
        ]
    node.body = []
    return ast.dump(tree)


def check(engine, key, raw, hidden=False):
    t = TASKS[key]
    p = PINS[key]
    parsed = parse(key, raw)

    def result(status, actual=None):
        return dict(
            **parsed, check=status, observed=actual, failed=score_cases(key, actual, hidden)
        )

    if not parsed["patch"]:
        return result("invalid")
    source = WORK / "base" / key
    rel = p["source"].removeprefix("src/")
    text = (source / rel).read_text()
    if identity(text) != p["base"][rel] or text.count(p["snippet"]["body"]) != 1:
        raise ValueError("wrong target")
    body = apply_to(p["snippet"], raw)
    proposal = text.replace(p["snippet"]["body"], body)
    try:
        if outside(text, t["symbol"]) != outside(proposal, t["symbol"]):
            return result("scope")
        compile(proposal, "<candidate>", "exec")
    except (SyntaxError, ValueError, OverflowError, RecursionError):
        return result("scope")
    probes = t["hidden"] if hidden else [t["example"], *t["controls"]]
    with TemporaryDirectory(dir=WORK, prefix="trial-") as tmp:
        root = Path(tmp) / "src"
        shutil.copytree(source, root)
        (root / rel).write_text(proposal)
        validate(root, p["base"] | {rel: identity(proposal)})
        try:
            actual = engine.run(root, key, probes)
        except ValueError:
            return result("guest")
    return result("evaluated", actual)
