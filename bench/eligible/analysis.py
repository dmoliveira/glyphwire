"""Separate model failures from local decisions and identify avoidable model calls."""

from collections import Counter

from .routing import route
from .study import ARMS, MODELS, ROOT, fixtures, replay


def compare(model):
    cases = {key: (text, pages) for key, text, pages, _ in fixtures()}
    rows = replay(ROOT / f"{model}.jsonl")
    for arm in ARMS:
        selected = [row for row in rows if row["arm"] == arm]
        correct = Counter((r["expected"] == "hold", r["passed"]) for r in selected)
        counts = Counter(r["outcome"] for r in selected)
        calls = [
            r for r in selected if route(*cases[r["task_id"]]) in ("hold", "unit", "roundtrip")
        ]
        cost = sum(r["prompt_tokens"] + r["completion_tokens"] for r in selected)
        saved = sum(r["prompt_tokens"] + r["completion_tokens"] for r in calls)
        print(
            model,
            arm,
            "correct holds",
            correct[True, True],
            "correct choices",
            correct[False, True],
            "outcomes",
            dict(counts),
            "explicit",
            len(calls),
            "tokens",
            saved,
            "of",
            cost,
        )
        if any(route(*cases[r["task_id"]]) != r["expected"] for r in calls):
            raise ValueError("incorrect direct replacement")
        if len(calls) != 10:
            raise ValueError("unexpected direct coverage")


if __name__ == "__main__":
    for name in MODELS:
        compare(name)
