"""Reproducible registered reads, including three counterexamples to overbroad claims."""

import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from glyphwire._json import dump
from glyphwire.reads import checked_read

from .read_cases import cases, false_contracts, reference

OUT = Path("results/reads/registered.json")


def upper(errors, n, alpha=0.05):
    """Exact one-sided upper limit on a binomial proportion, in [0,1]."""
    if not (0 < alpha < 1 and type(errors) is int and type(n) is int and 0 <= errors <= n):
        raise ValueError("invalid counts")
    if n == 0:
        return None
    if errors == n:
        return 1.0
    if not errors:
        return -math.expm1(math.log(alpha) / n)
    # Sum in log space so large error counts do not overflow.
    constants = [
        math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1) for k in range(errors + 1)
    ]
    lo, hi = 0.0, 1.0
    for _ in range(52):
        p = (lo + hi) / 2
        a, b = math.log(p), math.log1p(-p)
        cdf = math.fsum(math.exp(term + k * a + (n - k) * b) for k, term in enumerate(constants))
        if cdf > alpha:
            lo = p
        else:
            hi = p
    return hi


def rate(n, d):
    return round(100 * n / d, 4) if d else None


def describe(rows):
    n = rows["n"]
    a = rows["released"]
    target = rows["answerable"]
    cap = upper(rows["wrong"], a)
    return {
        k: rows[k]
        for k in (
            "n",
            "answerable",
            "correct",
            "released",
            "wrong",
            "missing",
            "deferred",
            "avoidable",
            "necessary",
            "lost_scope",
            "wrong_value",
        )
        if k in rows or k not in ("lost_scope", "wrong_value")
    } | {
        "coverage_pct": rate(a, n),
        "useful_pct": rate(rows["correct"], target),
        "risk_pct": rate(rows["wrong"], a),
        "wrong_upper95_pct": round(cap * 100, 6) if cap is not None else None,
        "target_met": bool(a and target and cap <= 0.01 and rows["correct"] >= 0.75 * target),
    }


def observe(c, expected, answer):
    c["n"] += 1
    c["answerable"] += expected is not None
    c["deferred"] += answer is None
    c["necessary"] += answer is None and expected is None
    c["avoidable"] += answer is None and expected is not None
    if answer is not None:
        c["released"] += 1
        c["correct"] += answer == expected
        c["wrong"] += answer != expected
        c["missing"] += answer == {"status": "missing"}
        if answer != expected:
            c["lost_scope" if expected is None else "wrong_value"] += 1


def evaluate():
    digest = hashlib.sha256()
    totals = defaultdict(Counter)
    by_seed = defaultdict(Counter)
    by_kind = defaultdict(Counter)
    wrong = []
    worlds = 0
    for ex in cases():
        expected, broad, strict, count = reference(ex)
        worlds += count
        result = checked_read(ex.frame)
        value = None if result["status"] == "defer" else result
        options = ex.frame["query"]["optional"]
        for method, reply in (
            ("no_extra_filters", broad),
            ("all_extra_filters", strict),
            ("reject_optional", None if options else broad),
            ("enumerate", expected),
            ("verified", value),
        ):
            observe(totals[method], expected, reply)
        if value != expected:
            wrong.append(ex.name)
        observe(by_kind[ex.kind], expected, value)
        observe(by_seed[ex.name.split("-")[0]], expected, value)
        digest.update(dump([ex.name, ex.kind, ex.frame, result, expected]).encode() + b"\n")
    negative = []
    for name, frame, expected in false_contracts():
        result = checked_read(frame)
        negative.append(
            {"case": name, "actual": result, "intended": expected, "wrong": result != expected}
        )
    return {
        "versions": 1,
        "cases_sha256": digest.hexdigest(),
        "interpretations": worlds,
        "methods": {m: describe(c) for m, c in totals.items()},
        "by_seed": {m: describe(c) for m, c in by_seed.items()},
        "by_kind": {m: describe(c) for m, c in sorted(by_kind.items())},
        "differences": wrong,
        "negative": negative,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    data = evaluate()
    if args.write:
        OUT.parent.mkdir(exist_ok=True, parents=True)
        OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    if data != json.loads(OUT.read_text()):
        raise ValueError("registered read results changed")
    print("Enumerated", data["interpretations"], "interpretations")
    for key, r in data["methods"].items():
        print(key, dump(r))
    print(
        "Differing decisions",
        len(data["differences"]),
        "wrong caller declarations",
        sum(t["wrong"] for t in data["negative"]),
    )


if __name__ == "__main__":
    main()
