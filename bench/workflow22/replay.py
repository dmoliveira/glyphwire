"""Independent execution replay. Reuse only identical modules and query lists within a run."""

import sys
from pathlib import Path

from glyphwire._json import dump

from ..checked_edits.guest import Engine
from ..checked_edits.trial import records, require
from ..upstream.patches import identity
from .cases import CASES, OUT, fixture, read, run
from .prefetch import parse
from .study import patch, walk
from .upstream import execute, versions


def replay(dest, root=OUT):
    dest.mkdir(parents=True, exist_ok=True)
    engine = Engine()
    seen = {}

    def check(k, s, q, expected):
        if s is None:
            require(expected is None, "invalid patch")
            return
        key = identity(dump([k, s, q]))
        if key not in seen:
            seen[key] = run(engine, k, s, q)
            print(k, len(q), len(seen), flush=True)
        require(seen[key] == expected, "changed result " + k)

    refs = read("reference")
    for k in CASES:
        a, b, _ = fixture(k)
        ref = refs[k]
        check(k, a, ref["q"], ref["good"])
        check(k, b, ref["q"], ref["broken"])
    for r, g in zip(
        walk(records(root / "live.jsonl")), records(root / "grades.jsonl"), strict=True
    ):
        k = r["key"]
        s = patch(r, r["reply"]) if r["patch"] else None
        q = refs[k]["q"]
        check(k, s, q[:4], r["observed"])
        check(k, s, q[4:], g["observed"])
    for r, g in zip(
        records(root / "inline.jsonl"), records(root / "inline-grades.jsonl"), strict=True
    ):
        check(r["key"], parse(r), refs[r["key"]]["q"], g["observed"])
    grades = read("upstream")
    tests = {}
    for _, p, s in versions(root):
        key = p + "/" + identity(s)
        if key not in tests:
            tests[key] = execute(engine, p, s)
            require(tests[key] == grades[key], "changed upstream " + p)
            print(p, len(tests), flush=True)
    require(tests == grades, "missing grades")
    (dest / "replay.json").write_text(dump(dict(observations=seen, upstream=tests)) + "\n")
    print("Replayed all distinct modules and input sequences")


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
