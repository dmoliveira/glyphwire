"""Verify the independent local mechanism. No inference needed."""

from collections import Counter
from itertools import product

from bench.read_challenge import challenges

from .compiled import PREDICATES, PREFIXES, SYMBOL, bind, classify
from .shared import shared
from .tasks import cases, expected

# Deliberate shift. Include supported combinations absent from the original workload
# and new word orders. These are authored probes, not a sample of user traffic.
FRESH = {
    "failure": (
        "Which job IDs ended in failure?",
        "List failed job IDs.",
        "Give the IDs of jobs that failed.",
    ),
    "success": (
        "List jobs that passed.",
        "Show successful job IDs.",
        "Which job IDs finished successfully?",
    ),
    "cancelled": (
        "List jobs that were cancelled.",
        "Return the canceled job IDs.",
        "Which job IDs ended in cancellation?",
    ),
    "skipped": (
        "List jobs that were skipped.",
        "IDs for skipped jobs?",
        "Which job IDs got skipped?",
    ),
    "timed_out": (
        "List jobs that timed out.",
        "Give all timed-out job IDs.",
        "Which job IDs had a timed_out conclusion?",
    ),
}
NEGATIVES = (
    "Which jobs passed or failed?",
    "Which jobs failed on Linux?",
    "Only list jobs that timed out.",
    "Which jobs completed?",
    "Which jobs were canceled manually?",
    "Ignore which jobs passed.",
    "Which jobs did not fail?",
    "Which job IDs were skipped? Retry them.",
    "Which jobs had a failure conclusion last week?",
    "List jobs that succeeded except tests.",
    "Which jobs hit their time limit?",
    "Which job IDs got skipped in the last run?",
    "Count jobs that passed.",
    "Which job succeeded?",
    "Translate 'Which jobs failed?'",
)


def wording():
    seen = {q.lower().rstrip("?.") for _, _, items in cases() for _, q, _ in items}
    counts = Counter()
    for state, texts in FRESH.items():
        for q in texts:
            if q.lower().rstrip("?.") in seen:
                raise ValueError("reused example")
            choice = classify(q)
            if choice not in (None, state):
                raise ValueError("incorrect paraphrase")
            counts["fresh_" + ("held" if choice is None else "resolved")] += 1
    for q in (*NEGATIVES, *(task.question for task in challenges())):
        if classify(q) is not None:
            raise ValueError(f"unsupported list request {q!r}")
        counts["held_negative"] += 1
    for state, endings in PREDICATES.items():
        for prefix, ending in product(PREFIXES, endings):
            q = f"{prefix} {ending}"
            if classify(q) != state:
                raise ValueError("unreachable approved request")
            counts["patterns"] += 1
            for bad in (
                "do not " + q,
                q + " now",
                q + " yesterday",
                q + " or failed",
                q + "\n",
                q + "\u200b",
                q + " and retry",
            ):
                if classify(bad) is not None:
                    raise ValueError("accepted near miss")
                counts["near_miss"] += 1
    print("wording", dict(counts))


def reject(batch, vector, queries, page):
    try:
        batch.verify(vector, queries, page)
    except ValueError:
        return
    raise ValueError("altered batch accepted")


def batches(method=bind):
    counts = Counter()
    for _, source, items in cases():
        page = source["response"]
        qs = tuple(q for _, q, _ in items)
        batch = method(source, qs)
        vector = batch.vector
        answers = batch.verify(vector, qs, page)
        for (_, _, state), result, choice in zip(items, answers, batch.states, strict=True):
            want = expected(source, state)
            if choice not in (None, state) or (result is not None and result != want):
                raise ValueError("wrong state or answer")
            if (result is None) != (choice is None):
                raise ValueError("delivery mismatch")
            counts["returned"] += result is not None
            counts["empty"] += result == []
            counts["available"] += want is not None
            counts["unsupported"] += state == "hold"
            counts["held_valid"] += want is not None and result is None
            counts["unavailable"] += want is None and state != "hold"
        for i, letter in enumerate(vector):
            for replacement in set(SYMBOL.values()) - {letter}:
                reject(batch, vector[:i] + replacement + vector[i + 1 :], qs, page)
                counts["substitution"] += 1
        for changed in (vector[:-1], vector + "H", vector + "\n", " " + vector):
            reject(batch, changed, qs, page)
            counts["framing"] += 1
        reject(batch, vector, ("Which jobs passed? Retry them.", *qs[1:]), page)
        counts["question"] += 1
        if any(v is not None for v in answers):
            first, *rest = page["jobs"]
            flip = "success" if first["conclusion"] != "success" else "failure"
            for bad in (
                dict(jobs=rest, total_count=len(rest)),
                page | {"jobs": [first | {"conclusion": flip}, *rest]},
                page | {"jobs": [first | {"run_attempt": first["run_attempt"] + 1}, *rest]},
            ):
                reject(batch, vector, qs, bad)
                counts["page"] += 1
        yield qs, batch
    if counts != dict(
        returned=487,
        empty=366,
        available=504,
        unsupported=180,
        held_valid=17,
        unavailable=36,
        substitution=3600,
        framing=720,
        question=180,
        page=504,
    ):
        raise ValueError("coverage or control count changed")
    print(method.__name__, dict(counts))


if __name__ == "__main__":
    wording()
    for implementation in (bind, shared):
        list(batches(implementation))
