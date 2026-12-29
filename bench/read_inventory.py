"""Compare both interfaces on paired inventory violations and deliberate blind spots."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from glyphwire import ReadContract, checked_read
from glyphwire._json import dump

from .read_faults import FAULTS, deliveries

OUT = Path("results/reads/inventory.json")
TYPES = {"valid": FAULTS[:2], "detectable": FAULTS[2:-2], "outside": FAULTS[-2:]}


def score():
    digest = hashlib.sha256()
    by = defaultdict(lambda: defaultdict(Counter))
    totals = defaultdict(lambda: defaultdict(Counter))
    for sample in deliveries():
        group = next(k for k, v in TYPES.items() if sample.kind in v)
        outputs = {
            "declared": checked_read(sample.delivery),
            "bound": ReadContract(sample.contract).check(sample.delivery),
        }
        digest.update(
            dump(
                [sample.name, sample.kind, sample.contract, sample.delivery, sample.target, outputs]
            ).encode()
            + b"\n"
        )
        for name, answer in outputs.items():
            released = answer["status"] != "defer"
            metrics = {
                "n": 1,
                "released": int(released),
                "correct_value": int(answer == sample.target),
                "wrong_value": int(released and answer != sample.target),
                "deferred": int(not released),
            }
            by[sample.kind][name].update(metrics)
            totals[group][name].update(metrics)
    return dict(sha256=digest.hexdigest(), groups=totals, by_kind=by)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    report = score()
    if args.write:
        OUT.write_text(json.dumps(report, indent=2) + "\n")
    if json.loads(OUT.read_text()) != report:
        raise ValueError("inventory results changed")
    print(json.dumps(report["groups"]))
    print(
        json.dumps({k: v["bound"] for k, v in report["by_kind"].items() if k in TYPES["outside"]})
    )


if __name__ == "__main__":
    main()
