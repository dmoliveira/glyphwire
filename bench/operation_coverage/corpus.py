"""Explicit package slices only. No package code is imported."""

import ast
import hashlib
import json
import subprocess
import tokenize
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from ..diagnostics_run import executable
from ..dispatch.study import PACKAGES, snapshot

OUT = Path("results/operation-coverage")


def run(cmd, root, ok=(0,)):
    result = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=120)
    if result.returncode not in ok or result.stderr:
        raise RuntimeError((result.returncode, result.stderr[:240], result.stdout[:240]))
    return result.stdout


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def fingerprint(text):
    tree = ast.parse(text, type_comments=True)
    comments = [
        (t.start[0], t.string)
        for t in tokenize.generate_tokens(StringIO(text).readline)
        if t.type == tokenize.COMMENT
    ]
    return ast.dump(tree), comments


def definitions(files):
    index = {}
    for p, text in files.items():
        for n in ast.parse(text).body:
            if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                index.setdefault((p.split("/")[0], n.name), []).append((p, n.lineno))
    return index


def audit():
    files = snapshot()
    real = {p: PACKAGES[p.split("/")[0]] + "/" + p.split("/")[1] for p in files}
    index = definitions(files)
    work = {}
    ruff = executable()
    base = Path("runs/operation-coverage").resolve()
    mypy = [str(base / "env/bin/python"), "-m", "mypy"]
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for p, text in files.items():
            (root / real[p]).parent.mkdir(parents=True, exist_ok=True)
            (root / real[p]).write_text(text)
        # Check each module in isolation from the package dependency environment.
        (root / "mypy.ini").write_text("[mypy]\n")
        if not run([*mypy, "--version"], root).startswith("mypy 1.18.2 "):
            raise ValueError("pin mypy")
        for pkg in sorted({p.split("/")[0] for p in files}):
            paths = sorted(p for p in files if p.startswith(pkg + "/"))
            types = run(
                [
                    *mypy,
                    "--config-file=mypy.ini",
                    "--no-incremental",
                    "--follow-imports=skip",
                    "--ignore-missing-imports",
                    "--python-version=3.12",
                    "--output=json",
                    "--no-error-summary",
                    "--explicit-package-bases",
                    *(real[p] for p in paths),
                ],
                root,
                (0, 1),
            )
            errors = [json.loads(line) for line in types.splitlines()]
            if any(e["file"] not in real.values() for e in errors):
                raise ValueError("foreign path")
            for p in paths:
                work[p] = dict(
                    errors=[
                        dict(line=e["line"], code=e["code"])
                        for e in errors
                        if e["file"] == real[p] and e["severity"] == "error"
                    ]
                )
        cmd = [
            ruff,
            "format",
            "--isolated",
            "--no-cache",
            "--target-version=py312",
            "--line-length=100",
        ]
        run([*cmd, "."], root)
        run([*cmd, "--check", "."], root)
        for p, text in sorted(files.items()):
            out = (root / real[p]).read_text()
            compile(out, p, "exec")
            imports = []
            tree = ast.parse(text)
            for n in tree.body:
                if (
                    isinstance(n, ast.ImportFrom)
                    and n.level == 1
                    and n.module
                    and "." not in n.module
                ):
                    for a in n.names:
                        candidates = index.get((p.split("/")[0], a.name), [])
                        imports.append(
                            dict(line=n.lineno, name=a.name, module=n.module, candidates=candidates)
                        )
            work[p].update(
                changed=text != out,
                eligible=text != out and fingerprint(text) == fingerprint(out),
                formatted=sha(out),
                original=sha(text),
                imports=imports,
            )
    return work


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
