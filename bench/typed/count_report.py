"""Exact coverage and independent page checks for the separate composition experiment."""

import argparse
import json
from collections import Counter
from random import Random

from bench.actions_report import CASES
from bench.coverage.challenge import positive as lists
from bench.coverage.study import samples
from bench.job_sets import QUESTIONS
from bench.repeated.tasks import cases
from glyphwire.job_page import make_binding

from .compose import compose
from .count_cases import mixed, positive
from .dispatch import HOLD, Read, deliver, resolve
from .study import ROOT
from .tasks import expected, fixtures

FILE = ROOT / "composition.json"


def check(row, query, target, counts):
    want = expected(row, target)
    old = resolve(query)
    new = compose(query)
    if new not in (None, target) or old not in (None, new):
        raise ValueError("wrong type, filter, or lost approval")
    if target == HOLD:
        counts["unsupported"] += 1
        return
    counts["answerable"] += want is not None
    counts["unavailable"] += want is None
    if new is None:
        return
    canonical = CASES[new.state][0] if new.mode == "Count" else QUESTIONS[new.state]
    page = row["response"]
    try:
        binding = make_binding(row["run"], row["attempt"], page, canonical)
    except ValueError:
        if want is not None:
            raise
        return
    permission = (new, binding)
    value = deliver(page, permission, new)
    if type(value) is not type(want) or value != want or value is None:
        raise ValueError("wrong delivery")
    counts["prior"] += old == new
    counts["composed"] += 1
    counts["zero"] += value == 0
    first, *rest = page["jobs"]
    flip = "failure" if first["conclusion"] != "failure" else "success"
    for bad in (
        dict(jobs=rest, total_count=len(rest)),
        page | dict(jobs=[first | dict(conclusion=flip), *rest]),
        page | dict(jobs=[first | dict(run_attempt=row["attempt"] + 1), *rest]),
    ):
        if deliver(bad, permission, new) is not None:
            raise ValueError("changed records accepted")
        counts["blocked"] += 1


def score():
    development = Counter()
    old = set()
    for _, row, q, target in fixtures():
        check(row, q, target, development)
        old.add(q.lower().rstrip("?."))
    new = set()
    by_group = {}
    for group, q, s in positive():
        key = q.lower().rstrip("?.")
        if key in old or key in new:
            raise ValueError("repeated question")
        new.add(key)
        target = Read("Count", s)
        counts = by_group.setdefault(group, Counter())
        counts["n"] += 1
        counts["prior"] += resolve(q) == target
        counts["composed"] += compose(q) == target
    negatives = list(mixed())
    if any(compose(q) is not None for q in negatives):
        raise ValueError("unsupported request released")
    for _, _, q, state in lists():
        if compose(q) != resolve(q) or compose(q) not in (None, Read("List", state)):
            raise ValueError("changed list interpretation")
    records = [row for _, row, _ in cases()] + samples()
    checks = Counter()
    for seed in (99013, 99017, 99041):
        pages = Random(seed).sample(records, len(new))
        for row, (_, q, state) in zip(pages, positive(), strict=True):
            check(row, q, Read("Count", state), checks)
    return dict(
        development=development,
        wording=by_group,
        negative=len(negatives),
        unchanged_lists=len(list(lists())),
        delivery=checks,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--record", action="store_true")
    data = score()
    if p.parse_args().record:
        with FILE.open("x") as f:
            f.write(json.dumps(data, indent=2) + "\n")
    if json.loads(FILE.read_bytes()) != data:
        raise ValueError("changed result")
    print(data)
