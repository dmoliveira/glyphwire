"""Extract declarations from the current file map. Never execute generated code."""

import ast
import inspect
import re

from glyphwire._json import dump

from .projects import TASKS


def contract(files, path):
    """Support one direct import in these fixtures. Abstain on unsupported layouts."""
    line = files[path].splitlines()[0]
    py = re.fullmatch(r"from lib\.(\w+) import (\w+)", line)
    if py:
        source = files.get(f"lib/{py[1]}.py", "")
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return None
        if (
            len(tree.body) == 1
            and isinstance(fn := tree.body[0], ast.FunctionDef)
            and fn.name == py[2]
            and not fn.decorator_list
        ):
            return ast.unparse(fn).splitlines()[0]
    ts = re.fullmatch(r'import type \{ (\w+) \} from "\.\./lib/types";', line)
    if ts:
        source = files.get("lib/types.ts", "")
        if re.fullmatch(r"export interface " + ts[1] + r" \{\n(?:  \w+: number;\n)+\}\n", source):
            return " ".join(source.split())
    return None


def compile_expression(task, text):
    """Parse a single direct call or a numeric projection into a trusted operation."""
    if task.language == "python":
        expr = ast.parse(text, mode="eval").body
        if (
            not isinstance(expr, ast.Call)
            or not isinstance(expr.func, ast.Name)
            or expr.func.id != task.symbol.__name__
        ):
            raise ValueError("Use the original helper directly")
        values = [*expr.args, *(kw.value for kw in expr.keywords)]
        if not all(isinstance(v, ast.Name) and v.id in task.params for v in values):
            raise ValueError("Forward only calculate parameters")
        args = [v.id for v in expr.args]
        kwargs = {kw.arg: kw.value.id for kw in expr.keywords}
        if None in kwargs or len(kwargs) != len(expr.keywords):
            raise ValueError("Invalid keyword arguments")
        inspect.signature(task.symbol).bind(*args, **kwargs)
        return lambda r: task.symbol(*(r[k] for k in args), **{k: r[v] for k, v in kwargs.items()})
    match = re.fullmatch(r"row\.(\w+)(?:\s*([+-])\s*row\.(\w+))?", text)
    if not match:
        raise ValueError("Use one row field or two joined by + or -")
    a, op, b = match.groups()
    for key in (a, b):
        if key and key not in task.params:
            raise ValueError(f"Unknown property {key}")
    return lambda r: r[a] if not op else r[a] + r[b] if op == "+" else r[a] - r[b]


def check(task, text, hidden):
    try:
        fn = compile_expression(task, text)
    except (TypeError, ValueError, SyntaxError, RecursionError) as exc:
        return {"error": str(exc)[:180]}
    failures = []
    for i, (row, want) in enumerate(task.fixture(hidden)):
        got = fn(row)
        if got != want:
            failures.append([i, want, got])
    return {"failures": failures} if failures else {}


class Project:
    def __init__(self, name, arm):
        self.task = TASKS[name]
        self.target, self.files = self.task.files()
        self.expr = self.task.broken
        self.arm = arm
        self.read = set()
        self.reproduced = self.green = False
        self.writes = 0

    def call(self, name, args):
        path = args.get("path")
        if name == "list_files":
            return dump(sorted(self.files))
        if name == "read_file" and path in self.files:
            self.read.add(path)
            return self.files[path]
        if name == "write_expression" and path == self.target:
            text = args["expression"].strip().removesuffix(";").strip()
            if not text or len(text.encode()) > 300 or not text.isprintable():
                return "Use one printable expression of at most 300 bytes"
            self.writes += 1
            self.green = False
            self.expr = text
            self.target, self.files = self.task.files(text)
            return "Saved"
        if name == "run_tests":
            issue = check(self.task, self.expr, False)
            self.green = not issue
            self.reproduced |= bool(issue) and not self.writes
            if not issue:
                return dump({"passed": 6})
            result = dict(path=self.target, **issue)
            declaration = contract(self.files, self.target)
            if self.arm == "auto" and declaration:
                result["declaration"] = declaration
            return dump(result)
        return "Invalid path"

    def grade(self):
        return dict(
            reproduced=self.reproduced,
            read=self.target in self.read,
            scoped=bool(self.writes),
            green=self.green,
            hidden_failures=int(bool(check(self.task, self.expr, True))),
        )
