"""Reference checks for read-only producer receipts with separate source counterexamples."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from glyphwire import ReadContract
from glyphwire._json import dump

from .read_changes import EQUIVALENT, FAULTS, OUTSIDE, changes
from .read_faults import deliveries

OUT = Path("results/reads/receipts.json")
TYPES = {"valid": EQUIVALENT, "detectable": FAULTS, "outside": OUTSIDE}


def score():
    digest = hashlib.sha256()
    by = defaultdict(lambda: defaultdict(Counter))
    totals = defaultdict(lambda: defaultdict(Counter))
    for sample in changes():
        group = next(k for k, v in TYPES.items() if sample.kind in v)
        contract = ReadContract(sample.supplied)
        if group == "outside":
            receipt = contract.receipt(sample.packet)
        elif sample.kind == "clean":
            receipt = ReadContract(sample.policy).receipt(sample.original)
        outputs = {
            "bound": contract.check(sample.packet),
            "pinned": contract.verify(sample.packet, receipt),
        }
        digest.update(
            dump(
                [
                    sample.name,
                    sample.kind,
                    sample.packet,
                    sample.supplied,
                    receipt,
                    sample.target,
                    outputs,
                ]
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


def followup():
    # Revisit the specific two weaknesses of the inventory test. No new independent cases.
    checked = defaultdict(Counter)
    for ex in deliveries():
        if ex.kind == "clean":
            receipt = ReadContract(ex.contract).receipt(ex.delivery)
        elif ex.kind in ("altered_state", "wrong_inventory"):
            outcome = ReadContract(ex.contract).verify(ex.delivery, receipt)
            checked[ex.kind][outcome["status"]] += 1
    return checked


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    report = score()
    report["previous"] = followup()
    if args.write:
        OUT.write_text(json.dumps(report, indent=2) + "\n")
    if json.loads(OUT.read_text()) != report:
        raise ValueError("source receipt results changed")
    print(json.dumps(report["groups"]))
    print(json.dumps(report["previous"]))


if __name__ == "__main__":
    main()
