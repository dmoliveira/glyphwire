"""Offline archive verification. Never run a model, install packages, or execute proposed code."""

import argparse
import json

from . import audit, repeat, report
from .catalog import OUT, read
from .patches import identity
from .study import schedule


def require_equal(label, a, b):
    def canon(x):
        return json.dumps(x, sort_keys=True, allow_nan=False)

    if canon(a) != canon(b):
        raise ValueError("replay differs for " + label)


def check(block, quick, first=None):
    again = first is not None
    names = ("repeat", "repeat-grades") if again else ("trials", "grades")
    raw, grades = [(OUT / (k + ".jsonl")).read_text() for k in names]
    archived = read(block)
    if quick:
        require_equal("input digests", archived["inputs"], [identity(raw), identity(grades)])
        approved = set(read("repeat-reviewed" if again else "reviewed"))
        rows = [
            report.score(p, json.loads(r), json.loads(g), approved)
            for p, r, g in zip(schedule(again), raw.splitlines(), grades.splitlines(), strict=True)
        ]
        require_equal(block, archived["rows"], rows)
        chart = archived["second"] if again else archived
        require_equal("totals", chart["totals"], report.totals(rows, tuple(chart["totals"])))
    else:
        computed = repeat.analyze(first, raw, grades) if again else report.analyze(raw, grades)
        require_equal(block, archived, computed)
    print(block, len(archived["rows"]), "records verified", flush=True)
    return archived


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--quick",
        action="store_true",
        help="Verify rows, arm totals and audit only. Skip resampling.",
    )
    args = ap.parse_args()
    a = check("summary", args.quick)
    b = check("replication", args.quick, a)
    result = audit.analyze(a, b)
    require_equal("audit", result, read("audit"))
    print("Audit verified across", len(result["variants"]), "distinct functions")
    if not args.quick:
        from .publish import assets

        for name, content in assets().items():
            require_equal(name, (OUT / name).read_text(), content)
        print("Offline report and share card verified")


if __name__ == "__main__":
    main()
