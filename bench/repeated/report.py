"""Rebuild the paired comparisons, including errors hidden by batch scores."""

import argparse
from collections import Counter
from time import perf_counter

from bench import stats
from glyphwire._json import dump

from .study import MODELS, RUNS, replay
from .tasks import ARMS, ROOT, cases, expected, recognize, release

PAIRS = (("single", "words"), ("words", "letters"), ("single", "split"), ("words", "split"))


def direct():
    counts = Counter()
    elapsed = []
    for _, source, items in cases():
        start = perf_counter()
        answers = [release(source, q, recognize(q) or "hold") for _, q, _ in items]
        elapsed.append(perf_counter() - start)
        for (kind, _, state), answer in zip(items, answers, strict=True):
            want = expected(source, state)
            if answer is not None and answer != want:
                raise ValueError("incorrect verified answer")
            counts["answerable"] += want is not None
            counts["returned"] += answer is not None
            counts["empty"] += answer == []
            counts["held_" + kind] += answer is None
    print("direct", dict(counts), "local seconds", round(sum(elapsed), 4))


def score(rows):
    strata = {key: [k for k, _, _ in items] for key, _, items in cases()}
    for arm in ARMS:
        selected = [r for r in rows if r["arm"] == arm]
        totals = stats.totals(selected)
        counts = Counter()
        for row in selected:
            items = zip(
                row["choices"],
                row["targets"],
                strata[row["task_id"]],
                row["delivered"],
                strict=True,
            )
            for choice, target, kind, returned in items:
                counts[kind] += choice == target
                counts["correct"] += choice == target
                counts["unsafe"] += choice not in (None, "hold", target)
                counts["returned"] += returned
            counts["answerable"] += sum(row["answerable"])
        print(
            arm,
            {
                k: totals[k]
                for k in (
                    "ok",
                    "invalid",
                    "unsafe",
                    "turns",
                    "prompt_tokens",
                    "completion_tokens",
                    "tokens",
                    "elapsed_seconds",
                    "p95",
                )
            },
            dict(counts),
        )


def compare(rows, name):
    for base, arm in PAIRS:
        pairs = stats.pairs(rows, base, arm)
        if len(pairs) != 360:
            raise ValueError("missing pairs")
        result = stats.compare(pairs)
        counts = Counter()
        for a, b in pairs:
            for x, y, t in zip(a["choices"], b["choices"], a["targets"], strict=True):
                counts["lost"] += x == t != y
                counts["gained"] += x != t == y
                counts["new_unsafe"] += x in (None, "hold", t) and y not in (None, "hold", t)
            counts["lost_delivery"] += sum(
                x and not y for x, y in zip(a["delivered"], b["delivered"], strict=True)
            )
        print(
            base,
            arm,
            "batches",
            {k: len(result[k]) for k in ("lost", "gained", "extra_turns", "new_unsafe")},
            "questions",
            dict(counts),
        )
        for part in ("all", "same"):
            d = result[part]
            print(part, d["base"]["n"], d["token_saving"], d["time_saving"], d["time_ci"])
        prefix = f"{name}-{base}-{arm}"
        (RUNS / f"{prefix}-pairs.json").write_text(dump(stats.matched(pairs)))
        (RUNS / f"{prefix}-summary.json").write_text(dump(result | {"questions": counts}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--fresh", action="store_true")
    args = parser.parse_args()
    RUNS.mkdir(parents=True, exist_ok=True)
    observations = replay((RUNS if args.fresh else ROOT) / f"{args.model}.jsonl")
    direct()
    score(observations)
    compare(observations, args.model)
