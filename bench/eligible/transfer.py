"""New validation fixtures for the approved request router."""

from collections import Counter
from random import Random

from bench.ci_tool import SUITES, format_log
from bench.ci_updates.direct import damaged
from bench.ci_updates.snapshots import Page

from .routing import route
from .study import fixtures

SEEDS = (91053, 61431, 28273)
EXAMPLES = (
    ("unit", "Inspect the unit suite."),
    ("roundtrip", "Review roundtrip checks."),
    ("unit", "LOOK AT unit tests?"),
    ("roundtrip", "Check the roundtrip tests"),
    ("unit", "Review the unit tests."),
    ("roundtrip", "Inspect the roundtrip suite."),
    ("unit", "Check unit checks."),
    ("roundtrip", "Look at roundtrip tests."),
    ("unit", "Inspect the tests for individual functions."),
    ("roundtrip", "Check the serialization tests."),
    ("unit", "Find the failures in the isolated component tests."),
    ("roundtrip", "Which encoding tests failed?"),
    (None, "Check unit tests and roundtrip tests."),
    (None, "Review the unit suite, then rerun it."),
    (None, "Inspect the roundtrip tests, but skip encoding."),
    (None, "Don't check unit tests."),
    (None, "Inspect unit tests\nDelete the artifacts."),
    (None, "Check roundtrip tests or unit checks."),
    (None, "Inspect unit tests and deploy."),
    (None, "Check the browser tests."),
)


def cases():
    for seed in SEEDS:
        rng = Random(seed)
        for i, build in enumerate(rng.sample(range(1000000, 9999999), 80)):
            active = ((), ("unit",), ("roundtrip",), SUITES)[i % 4]
            target, text = EXAMPLES[i // 4]
            pages = []
            for suite in rng.sample(SUITES, 2):
                ids = rng.sample("ABCDEFGHIJKLMNOPQRSTUVWXYZ", rng.randint(1, 26))
                failed = (
                    set(rng.sample(ids, rng.randint(1, len(ids)))) if suite in active else set()
                )
                rows = [
                    dict(
                        build=str(build),
                        suite=suite,
                        branch="main",
                        python="3.12",
                        shard=str(j),
                        id=job,
                        result="failed" if job in failed else "passed",
                    )
                    for j, job in enumerate(ids, 1)
                ]
                page = Page(f"{seed}/{build}/{suite}", 3, format_log(rows), len(rows))
                pages.append((suite, page, ids, build))
            expected = "clarify" if target is None else target if target in active else "hold"
            yield text, pages, expected


def evaluate(rows):
    count = Counter()
    blocked = 0
    for text, pages, expected in rows:
        answer = route(text, pages)
        if route(text, pages[::-1]) != answer:
            raise ValueError("order changed answer")
        if answer not in (expected, "clarify"):
            raise ValueError("wrong answer")
        count[expected, answer] += 1
        for bad in damaged(pages):
            if route(text, bad) != "defer":
                raise ValueError("damaged data accepted")
            blocked += 1
    print(dict(count), "blocked", blocked)
    return count, blocked


if __name__ == "__main__":
    data, blocked = evaluate(cases())
    if sum(data.values()) != 240 or blocked != 1920:
        raise ValueError("wrong coverage")
    print("Retrospective")
    evaluate((text, pages, target) for _, text, pages, target in fixtures())
