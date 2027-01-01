"""Recompute outputs from the public ledger without calling models or executing replies."""

import argparse
import json

from . import audit, report
from .cases import OUT, read
from .ledger import require


def same(a, b, name):
    require(
        json.dumps(a, sort_keys=True, allow_nan=False)
        == json.dumps(b, sort_keys=True, allow_nan=False),
        name + " changed",
    )


def verify(quick=False):
    expected = read("summary")
    actual = report.analysis(
        (OUT / "live.jsonl").read_text(),
        (OUT / "grades.jsonl").read_text(),
        draws=10 if quick else 100000,
    )
    if quick:
        for val in (actual, expected):
            for key in ("draws", "intervals", "shared_intervals", "speed"):
                del val[key]
    same(expected, actual, "analysis")
    print(len(actual["rows"]), "scheduled jobs and both policy ledgers verified", flush=True)
    follow = audit.analyze()
    same(read("audit"), follow, "audit")
    print(
        follow["requests"],
        "primary calls and",
        2 * len(follow["feedback"]["rows"]),
        "feedback calls verified",
        flush=True,
    )
    if not quick:
        from .bundle import verify as check_archive
        from .publish import assets

        for k, v in assets().items():
            same((OUT / k).read_text(), v, k)
        check_archive()
        print("Bootstrap, HTML and share kit verified")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--quick", action="store_true", help="Skip the full bootstrap and published assets"
    )
    verify(ap.parse_args().quick)
