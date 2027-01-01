"""Separate post-hoc differential replay. Never used for the primary grade."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire._json import dump, load

from .catalog import WORK, read
from .grade import program
from .patches import apply, identity
from .study import schedule


def cases(root, key):
    text = subprocess.check_output(
        [
            sys.executable,
            "-I",
            "-B",
            "-S",
            str(Path(__file__).with_name("extra_cases.py").resolve()),
            str(root.resolve()),
            key,
        ],
        cwd=root,
        timeout=20,
        env=dict(PATH=os.defpath, LANG="C.UTF-8"),
    )
    return load(text.decode())


def differential(raw, repeat=False):
    results = {}
    approved = set(read("repeat-reviewed" if repeat else "reviewed"))
    for p, line in zip(schedule(repeat), raw.splitlines(), strict=True):
        record = load(line)
        key = p["task"]
        if not p.items() <= record.items():
            raise ValueError("plan")
        try:
            body = apply(key, record["reply"])
        except ValueError:
            continue
        digest = identity(body)
        if digest not in approved:
            raise ValueError("needs review")
        if key not in results:
            results[key] = dict(reference=cases(WORK / "fixed" / key, key), variants={})
        data = results[key]
        if digest in data["variants"]:
            continue
        root = WORK / "base" / key
        rel, patched, _ = program(key, body, root)
        with TemporaryDirectory(dir=WORK, prefix="behavior-") as tmp:
            path = Path(tmp) / "project"
            shutil.copytree(root, path, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            (path / rel).write_text(patched)
            actual = cases(path, key)
        diffs = []
        for i, ((test, want), (label, got)) in enumerate(
            zip(data["reference"], actual, strict=True)
        ):
            if dump(test) != dump(label):
                raise ValueError("case drift")
            if dump(want) != dump(got):
                diffs.append(dict(index=i, actual=got))
        data["variants"][digest] = diffs
        print(key, digest[:10], len(actual), len(diffs), flush=True)
    return results


if __name__ == "__main__":
    result = differential(Path(sys.argv[1]).read_text(), "--repeat" in sys.argv)
    Path(sys.argv[2]).write_text(json.dumps(result, indent=2) + "\n")
