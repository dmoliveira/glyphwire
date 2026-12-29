"""Test suggestions without calling a tool or distributing source questions."""

import argparse
import json
from collections import Counter
from pathlib import Path

from .intent_routes import CLASSES, Router, normalize
from .intent_source import SHA256, URL, labels, read_archive
from .read_challenge import challenges

DEST = Path("results/accuracy/intents.json")
POLICIES = ("literal", "nearest", "margin", "typed", "checked")


def variations(q):
    stem = q.rstrip(".?")
    return {
        "negative": "Do not " + q,
        "scope": stem + " for another project?",
        "action": stem + " then close the issue.",
        "combined": stem + " and tell me the time in Oslo?",
        "translation": "Translate into Italian: " + q,
        "hidden": q[:1] + "\u200b" + q[1:],
    }


def score(judgments):
    result = {}
    for policy in POLICIES:
        correct = wrong = gained = lost = 0
        for gold, output in judgments:
            candidate = output[policy]
            hit = candidate == gold
            ref = output["literal"] == gold
            correct += hit
            wrong += candidate is not None and not hit
            gained += hit and not ref
            lost += ref and not hit
        result[policy] = dict(
            correct=correct,
            wrong=wrong,
            held=len(judgments) - correct - wrong,
            gained_over_literal=gained,
            lost_from_literal=lost,
        )
    return result


def suggestions(router, questions):
    counts = Counter()
    for q in questions:
        for policy, pred in router.classify(q).items():
            if pred is not None:
                counts[policy] += 1
    return {"n": len(questions), **{k: counts[k] for k in POLICIES}}


def evaluate(data):
    train = labels(data, "train")
    test = labels(data, "test")
    if not {k for _, k in test} <= CLASSES:
        raise ValueError("unmapped label in repository test")
    router = Router(train)
    evaluated = [(gold, router.classify(q)) for q, gold in test]
    unseen = [
        x for x, (q, _) in zip(evaluated, test, strict=True) if normalize(q) not in router.exact
    ]
    negatives = {part: [q for q, _ in labels(data, part)] for part in ("ubuntu", "stackoverflow")}
    negatives["ci"] = [c.question for c in challenges()]
    for q, _ in test:
        for k, v in variations(q).items():
            negatives.setdefault(k, []).append(v)
    counts = {k: suggestions(router, qs) for k, qs in negatives.items()}
    scores = score(evaluated)
    return {
        "source": {"url": URL, "sha256": SHA256},
        "train": len(train),
        "n": len(test),
        "unique_normalized": len({normalize(q) for q, _ in test}),
        "seen": len(test) - len(unseen),
        "scores": scores,
        "unseen": score(unseen),
        "classes": {k: score([row for row in evaluated if row[0] == k]) for k in sorted(CLASSES)},
        "negative_suggestions": counts,
        "eligible": {
            p: s["wrong"] == 0
            and s["correct"] * 2 >= len(test)
            and not any(row[p] for row in counts.values())
            for p, s in scores.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--archive", type=Path)
    source.add_argument("--fetch", action="store_true", help="download the pinned public archive")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    data = evaluate(read_archive(args.archive))
    if args.write:
        DEST.parent.mkdir(parents=True, exist_ok=True)
        DEST.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    elif json.loads(DEST.read_text()) != data:
        raise SystemExit("recomputed counts differ")
    for k, v in data.items():
        if k not in ("classes", "source", "negative_suggestions"):
            print(k, v)
    print("negatives", {k: v["checked"] for k, v in data["negative_suggestions"].items()})


if __name__ == "__main__":
    main()
