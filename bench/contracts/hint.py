"""Opt-in JSON filter for trusted test results and a caller-approved, bounded source map."""

import argparse
import ast
import re
import sys

from glyphwire._json import dump, load

from .projects import TASKS
from .workspace import Project, contract

MAX_INPUT = 64 * 1024
MAX_SOURCE = 8192
MAX_HINT = 200


def simple_python(source):
    """No rebinding, other imports, decorators or dynamic code in the caller."""
    body = ast.parse(source).body
    if len(body) != 2 or not isinstance(body[0], ast.ImportFrom):
        return False
    fn = body[1]
    if not isinstance(fn, ast.FunctionDef) or fn.decorator_list or len(fn.body) != 1:
        return False
    name = body[0].names[0].name
    params = fn.args
    if (
        params.posonlyargs
        or params.kwonlyargs
        or params.vararg
        or params.kwarg
        or params.defaults
        or name == fn.name
        or name in {arg.arg for arg in params.args}
    ):
        return False
    statement = fn.body[0]
    if not isinstance(statement, ast.Return) or not isinstance(statement.value, ast.Call):
        return False
    callee = statement.value.func
    return isinstance(callee, ast.Name) and callee.id == name


def supported(files, path, hint):
    if not hint or len(hint) > MAX_HINT or not hint.isascii():
        return False
    if path.endswith(".py"):
        # Keep only plain numeric signatures. In particular, never attach arbitrary defaults.
        if not re.fullmatch(r"def [a-zA-Z_]\w*\([a-zA-Z_0-9: ,*=]*\) -> int:", hint):
            return False
        if not simple_python(files[path]):
            return False
        fn = ast.parse(hint + " pass").body[0]
        args = fn.args
        if args.vararg or args.kwarg or getattr(fn, "type_params", []):
            return False
        if not all(
            isinstance(arg.annotation, ast.Name) and arg.annotation.id == "int"
            for arg in args.args + args.kwonlyargs
        ):
            return False
        return all(
            v is None
            or (isinstance(v, ast.Constant) and type(v.value) is int and v.value in (0, 1))
            for v in args.defaults + args.kw_defaults
        )
    if path.endswith(".ts"):
        fields = re.findall(r"(\w+): number;", hint)
        if not fields or len(fields) != len(set(fields)):
            return False
        name = hint.split()[2]
        return bool(
            re.fullmatch(
                r"import type \{ " + re.escape(name) + r' \} from "\.\./lib/types";\s*'
                r"export function \w+\(row: " + re.escape(name) + r"\): number \{\s*"
                r"return row\.\w+(?:\s*[-+]\s*row\.\w+)?;\s*\}\s*",
                files[path],
            )
        )
    return False


def attach(result, files):
    """A missing, ambiguous or unsupported import leaves the original result unchanged."""
    if type(result) is not dict:
        raise ValueError("expected result object")
    path = result.get("path")
    if (
        type(path) is not str
        or not re.fullmatch(r"app/[A-Za-z_]\w*\.(py|ts)", path)
        or "declaration" in result
        or "passed" in result
        or not (result.get("error") or result.get("failures"))
    ):
        return result
    if type(files) is not dict or path not in files or len(files) != 2:
        return result
    if any(type(s) is not str or not s or len(s.encode()) > MAX_SOURCE for s in files.values()):
        return result
    try:
        hint = contract(files, path)
        if supported(files, path, hint):
            return result | dict(declaration=hint)
    except (ValueError, IndexError, SyntaxError, RecursionError):
        pass
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example", choices=sorted(TASKS))
    args = parser.parse_args()
    if args.example:
        w = Project(args.example, "paths")
        print(dump(dict(result=load(w.call("run_tests", {})), files=w.files)))
        return
    raw = sys.stdin.buffer.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        parser.error("expected a JSON object up to 64 KiB")
    try:
        item = load(raw.decode())
        if type(item) is not dict or set(item) != {"result", "files"}:
            raise ValueError
        print(dump(attach(item["result"], item["files"])))
    except ValueError:
        parser.error("expected a JSON object with result and files")


if __name__ == "__main__":
    main()
