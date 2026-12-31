"""Inspect one failing suite, hold on ambiguous evidence, and reject damaged pages."""

from collections import Counter
from dataclasses import replace
from random import Random

from bench.ci_tool import SUITES, format_log

from .choose import summary
from .snapshots import Page

SEEDS = (92281, 56033, 18311)


def select(pages, build, session):
    """Inputs are trusted, complete snapshots with separately retained inventories."""
    if len(pages) != len(SUITES) or {p[0] for p in pages} != set(SUITES):
        return "defer"
    failing = []
    for suite, page, ids, supplied in pages:
        if supplied != build or page.scope != f"{session}/{build}/{suite}":
            return "defer"
        try:
            count = summary(suite, page, ids, build)
        except ValueError:
            return "defer"
        if count:
            failing.append(suite)
    return failing[0] if len(failing) == 1 else "hold"


def cases():
    for seed in SEEDS:
        rng = Random(seed)
        for index, build in enumerate(rng.sample(range(10000, 99999), 80)):
            failing = ((), ("unit",), ("roundtrip",), SUITES)[index % 4]
            pages = []
            for suite in rng.sample(SUITES, len(SUITES)):
                ids = rng.sample("ABCDEFGHIJKLMNOPQRSTUVWXYZ", rng.randint(1, 26))
                failed = (
                    set(rng.sample(ids, rng.randint(1, len(ids)))) if suite in failing else set()
                )
                rows = [
                    dict(
                        build=str(build),
                        suite=suite,
                        branch="main",
                        python="3.12",
                        shard=str(i),
                        id=job,
                        result="failed" if job in failed else "passed",
                    )
                    for i, job in enumerate(ids, 1)
                ]
                page = Page(f"{seed}/{build}/{suite}", 3, format_log(rows), len(rows))
                pages.append((suite, page, ids, build))
            yield pages, build, seed, failing[0] if len(failing) == 1 else "hold"


def damaged(pages):
    first, second = pages
    suite, page, ids, build = first
    shorter = replace(page, raw=page.raw.rsplit("\n", 2)[0] + "\n", count=page.count - 1)
    yield [second]
    yield [first, first]
    yield [(suite, shorter, ids, build), second]
    yield [(suite, replace(page, revision=2), ids, build), second]
    yield [(suite, replace(page, scope="elsewhere/" + page.scope), ids, build), second]
    yield [(suite, replace(page, raw=page.raw.replace("build=", "build=1")), ids, build), second]
    yield [(suite, replace(page, raw=page.raw.replace("result=", "state=", 1)), ids, build), second]
    yield [(suite, page, ids[:-1], build), second]


def check():
    results = Counter()
    blocked = 0
    for pages, build, seed, expected in cases():
        actual = select(pages, build, seed)
        if actual != expected or select(pages[::-1], build, seed) != expected:
            raise ValueError("incorrect suite decision")
        results[actual] += 1
        for wrong in damaged(pages):
            if select(wrong, build, seed) != "defer":
                raise ValueError("accepted damaged evidence")
            blocked += 1
    print("Direct, zero model calls", dict(results), "blocked", blocked)
    if results != {"unit": 60, "roundtrip": 60, "hold": 120} or blocked != 1920:
        raise ValueError("incomplete test")


if __name__ == "__main__":
    check()
