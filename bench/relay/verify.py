"""Re-score the archived sessions locally without consuming model quota."""

import argparse
import json

from glyphwire._json import load

from . import chain, checks, guard, references, report, sensitivity, transfer
from .data import OUT
from .study import schedule


def require(name, observed):
    # A Python tuple and its JSON list have the same wire representation.
    expected = json.loads((OUT / (name + ".json")).read_text())
    if json.dumps(observed, sort_keys=True, allow_nan=False) != json.dumps(
        expected, sort_keys=True, allow_nan=False
    ):
        raise ValueError(f"{name} replay differs")
    print(name, "verified", flush=True)


def live():
    for name, file, variant in (
        ("summary", "trials", None),
        ("output", "references", references),
        ("validation", "replication", transfer),
    ):
        raw = (OUT / (file + ".jsonl")).read_text()
        result = report.analyze(raw, variant)
        require(name, result)
        plans = variant.schedule() if variant else schedule()
        for (p, page), line in zip(plans, raw.splitlines(), strict=True):
            record = load(line)
            if variant is references:
                bound = guard.Bound(page, p["target"], p["arm"])
                answer = bound.finish(record["reply"])
                expected = [page.ids[i - 1] for i in references.oracle(page, p["target"])]
                if answer != {"status": "answer", "run": page.run, "ids": expected}:
                    raise ValueError("reference failed independent guard")
            elif report.decode(record["reply"], len(page.ids)) != [
                i for i, label in enumerate(page.labels, 1) if label == p["target"]
            ]:
                raise ValueError("status selection differs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--checks", action="store_true", help="Also repeat the fault and group-subset matrix"
    )
    parser.add_argument(
        "--tokens", action="store_true", help="Also require tokenizers and Study 16 inputs"
    )
    args = parser.parse_args()
    live()
    require("chain", chain.analyze((OUT / "consumers.jsonl").read_text()))
    require("sensitivity", sensitivity.audit())
    if args.checks:
        require("checks", checks.audit())
        require("guard", guard.audit())
    if args.tokens:
        from . import breakdown, sweep

        require("breakdown", breakdown.audit())
        require("transfer", transfer.offline())
        require("transport", sweep.offline())


if __name__ == "__main__":
    main()
