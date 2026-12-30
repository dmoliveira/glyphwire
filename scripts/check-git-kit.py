"""Post-release smoke test for the Glyphwire 0.4.0 Git example.

Run with the 0.4.0 or 0.5.0 wheel installed in a virtual environment, at the root
of a trusted full project checkout. No downloads or model calls.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from zipfile import ZipFile

BASE = "fec26c016e5cf3467cb3e8176177bb60732581a4"
RELEASE = "05782578eda013968a0996a6f4d4c308f9407b3f"
EXAMPLE = "examples/verified_git.py"


def git(*args):
    return subprocess.check_output(
        ["git", "--no-pager", "--no-replace-objects", *args],
        env=dict(os.environ, GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1"),
        timeout=30,
    )


def expected(left, right):
    """Independently score the four questions from Git's name/status output."""
    raw = git(
        "diff",
        "--name-status",
        "-z",
        "--no-relative",
        "--no-renames",
        "--no-ext-diff",
        "--no-textconv",
        left,
        right,
        "--",
    ).decode()
    if not raw or not raw.endswith("\0"):
        raise ValueError("missing change data")
    fields = raw[:-1].split("\0")
    changes = dict(zip(fields[1::2], fields[::2], strict=True))
    if len(changes) * 2 != len(fields):
        raise ValueError("duplicate path")
    python = sorted(p for p in changes if p.endswith(".py"))
    modified = [p for p in python if changes[p] == "M"]
    return {
        "paths": len(changes),
        "tests": sorted(p for p in changes if p.startswith("tests/")),
        "added_py": sum(changes[p] == "A" for p in python),
        "changed_py": python if python == modified else None,
    }


def check(script, left, right, key, want):
    raw = subprocess.check_output([sys.executable, "-I", script, left, right, key], timeout=50)
    if json.dumps(json.loads(raw), sort_keys=True) != json.dumps(want, sort_keys=True):
        raise ValueError(f"unexpected result for {right} {key}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--kit", type=Path, help="also compare the example in the downloaded release ZIP"
    )
    args = parser.parse_args()
    if version("glyphwire") not in ("0.4.0", "0.5.0"):
        parser.error("run under a 0.4.0 or 0.5.0 installation")
    commits = (
        git("rev-list", "--first-parent", "--reverse", f"{BASE}..{RELEASE}").decode().splitlines()
    )
    if (
        len(commits) != 13
        or commits[-1] != RELEASE
        or git("rev-parse", commits[0] + "^").decode().strip() != BASE
    ):
        raise ValueError("expected complete release history")
    pairs = list(zip([BASE, *commits[:-1]], commits, strict=True))
    pairs.append((BASE, RELEASE))
    code = git("show", RELEASE + ":" + EXAMPLE)
    if args.kit:
        with ZipFile(args.kit) as z:
            if z.getinfo(EXAMPLE).file_size != len(code) or z.read(EXAMPLE) != code:
                raise ValueError("example differs from released source")
    counts = Counter()
    with tempfile.TemporaryDirectory(prefix="example kit ") as tmp:
        script = Path(tmp) / "verified_git.py"
        script.write_bytes(code)
        for left, right in pairs:
            for key, value in expected(left, right).items():
                want = (
                    {"status": "answer", "value": value}
                    if value is not None
                    else {"status": "defer", "reason": "scope"}
                )
                check(script, left, right, key, want)
                counts[want["status"]] += 1
        for left, right in [
            ("HEAD", RELEASE),
            (BASE, RELEASE[:12]),
            (BASE, "0" * 40),
            (BASE, BASE),
        ]:
            check(script, left, right, "paths", {"status": "defer", "reason": "source"})
    if counts != Counter(answer=42, defer=14):
        raise ValueError(f"unexpected totals {counts}")
    print(
        "14 comparisons, 42 answers and 14 scope holds match the control. All 4 source checks held."
    )


if __name__ == "__main__":
    main()
