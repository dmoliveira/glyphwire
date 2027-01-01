"""Derive the entire scorecard from archived evidence without running any proposed patch."""

import argparse
import json

from .latency import profile
from .report import analysis, bind, raw_files
from .selection import summarize
from .sources import OUT, read, sha
from .trial import records, require


def same(actual, expected, what):
    def canonical(x):
        return json.dumps(x, sort_keys=True, allow_nan=False)

    require(canonical(actual) == canonical(expected), what + " changed")


def verify(quick=False):
    for v in read("pins").values():
        for notice in v["notices"].values():
            require(sha((OUT / notice["path"]).read_bytes()) == notice["published"], "notice drift")
    raw = raw_files()
    times = read("latency")
    same(profile(records(OUT / "live.jsonl"), times["samples"]), times["summary"], "preview")
    expected = read("summary")
    if quick:
        expected["draws"] = 0
        for c in expected["comparisons"].values():
            for k in ("intervals", "shared_intervals", "speed"):
                del c[k]
    actual = analysis(raw, 0 if quick else 100000)
    same(actual, expected, "results")
    print(
        len(actual["rows"]),
        "primary jobs,",
        actual["attempts"],
        "requests,",
        len(actual["diagnostic"]["pairs"]),
        "additional controls verified",
        flush=True,
    )
    if not quick:
        from . import contrast_report, secondary
        from .bundle import verify as check_bundle
        from .publish import assets

        trace = bind(raw)[-1]
        contrast = contrast_report.analyze()
        same(read("contrast-summary"), contrast, "prompt contrast")
        require(
            (OUT / "CONTRAST-RESULTS.md").read_text() == contrast_report.tables(contrast),
            "contrast tables",
        )
        pilots = secondary.analysis()
        same(read("secondary"), pilots, "additional experiments")
        require((OUT / "SECONDARY.md").read_text() == secondary.tables(pilots), "followup tables")
        same(
            summarize((OUT / "variants.jsonl").read_text(), trace), read("selection"), "stress test"
        )
        for name, text in assets().items():
            require((OUT / name).read_text() == text, "asset drift " + name)
        check_bundle()
        print("Bootstrap, check selection and report verified")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--quick",
        action="store_true",
        help="Skip bootstraps, mutation experiment and download checks.",
    )
    verify(ap.parse_args().quick)
