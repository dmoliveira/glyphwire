"""Verify the exact-letter follow-up without a running model."""

import argparse
import json
from pathlib import Path

from . import echo_cases
from .finish_report import ROOT, compare, equal, read_data, summarize
from .read_run import MODEL_HASHES


def regression(old, current):
    here = {r["task_id"]: r["passed"] for r in current}
    if len(here) != len(current) or any(r["arm"] != "echo" for r in current):
        raise ValueError("unexpected regression sweep")
    answers = {}
    for arm in ("copy", "reference", "checked", "direct"):
        before = {r["task_id"]: r["passed"] for r in old if r["arm"] == arm and r["rep"] == 0}
        if before.keys() != here.keys():
            raise ValueError("changed task identities")
        answers[arm] = dict(
            first_correct=sum(before.values()),
            gained=sorted(k for k in before if not before[k] and here[k]),
            lost=sorted(k for k in before if before[k] and not here[k]),
        )
    return dict(echo=summarize(current), versus=answers)


def report(path, model, prior, pairs_dir=None):
    meta, rows = read_data(path, model, echo_cases)
    oldmeta, old = read_data(prior, model)
    for key in ("model_sha256", "build", "client", "parameters"):
        if not equal(meta["environment"][key], oldmeta["environment"][key]):
            raise ValueError("different experiment settings")
    previous = regression(old, [r for r in rows if r["group"] == "regression"])
    new = [r for r in rows if r["group"] == "new"]
    comparisons = {}
    for baseline in ("copy", "reference"):
        pair_file = None
        if pairs_dir:
            pairs_dir.mkdir(parents=True, exist_ok=True)
            pair_file = pairs_dir / f"{model}-echo-{baseline}.json"
        result = compare(new, pair_file, arms=echo_cases.ARMS, baseline=baseline, candidate="echo")
        comparisons[baseline] = {k: v for k, v in result.items() if k not in ("arms", "always_A")}
    return meta | dict(
        prior_sha256=oldmeta["sha256"],
        regression=previous,
        arms=result["arms"],
        always_A=result["always_A"],
        comparisons=comparisons,
        reliability=all(c["reliability"] for c in comparisons.values()),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", choices=sorted(MODEL_HASHES), required=True)
    p.add_argument("--input", type=Path)
    p.add_argument("--prior", type=Path)
    p.add_argument("--pairs", type=Path)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    path = args.input or ROOT / ("echo-" + args.model)
    result = report(path, args.model, args.prior or ROOT / args.model, args.pairs)
    dest = path / "summary.json"
    if args.write:
        dest.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    elif not equal(json.loads(dest.read_text()), result):
        raise ValueError("echo summary differs")
    print(
        args.model,
        "regression",
        result["regression"]["echo"]["ok"],
        "of",
        result["regression"]["echo"]["n"],
    )
    for arm, data in result["arms"].items():
        print(arm, data["ok"], data["errors"], data["tokens"], data["elapsed_seconds"])
    for arm, item in result["comparisons"].items():
        print(arm, "reliability", item["reliability"], "speed", item["speed"])
        for k in ("all", "same"):
            r = item["compared"][k]
            print(k, r["time_saving"], r["time_ci"], r["token_saving"])


if __name__ == "__main__":
    main()
