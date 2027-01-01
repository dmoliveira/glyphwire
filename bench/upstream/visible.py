"""Replay only the 27 prompt examples against each reviewed patch, without a model."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire._json import dump, load

from .catalog import OUT, WORK, read
from .grade import program
from .patches import apply, identity
from .study import PROBES, schedule


def check(root, key):
    raw = subprocess.check_output(
        [
            sys.executable,
            "-I",
            "-B",
            "-S",
            str(Path(__file__).with_name("probes.py").resolve()),
            str(root.resolve()),
            key,
        ],
        cwd=root,
        timeout=20,
        env=dict(PATH=os.defpath, LANG="C.UTF-8"),
    )
    return load(raw.decode())


def replay():
    results = {}
    for repeat, name in [(False, "trials"), (True, "repeat")]:
        approved = set(read("repeat-reviewed" if repeat else "reviewed"))
        raw = (OUT / (name + ".jsonl")).read_text()
        for p, line in zip(schedule(repeat), raw.splitlines(), strict=True):
            r = load(line)
            if not p.items() <= r.items():
                raise ValueError("schedule")
            key = p["task"]
            body = apply(key, r["reply"])
            code = identity(body)
            if code not in approved:
                raise ValueError("review first")
            if code in results:
                continue
            base = WORK / "base" / key
            rel, patched, _ = program(key, body, base)
            with TemporaryDirectory(dir=WORK, prefix="visible-") as tmp:
                tree = Path(tmp) / "project"
                shutil.copytree(base, tree, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                (tree / rel).write_text(patched)
                observed = check(tree, key)
            if dump([case for case, _ in observed]) != dump([case for case, _, _ in PROBES[key]]):
                raise ValueError("case order")
            results[code] = observed
            print(key, code[:10], len(observed), flush=True)
    return results


if __name__ == "__main__":
    (WORK / "visible.json").write_text(json.dumps(replay(), indent=2) + "\n")
