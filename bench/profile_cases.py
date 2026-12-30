"""Prospective profile trial after observing the two models prefer different prompts."""

import random
from dataclasses import replace
from itertools import product

from . import echo_cases, finish_cases
from .controls import FAMILIES, example
from .host import arguments
from .live import schedule

ARMS = ("copy", "reference", "echo", "direct")
SEEDS = (470123, 470147, 470161)
ORDER = 470173
POSITIVE = (
    "For one hit, print its ID.",
    "Reply with the result letter if there is one.",
    "Give the ID alone for a match.",
    "For the matching entry, give its letter.",
    "When found, respond only with its ID.",
    "The successful reply is the one-letter ID.",
    "On a hit, send the letter and nothing else.",
    "If you locate it, output its ID.",
    "Write a matching ID as one uppercase letter.",
    "When there is a match, the reply should be just its letter.",
)
NEGATIVE = (
    "For zero results, send STOP.",
    "Use STOP when the lookup is empty.",
    "In the absence of a match, write STOP.",
    "Otherwise an empty result should read STOP.",
    "Send STOP if you cannot find a match.",
    "When the answer set is empty, print STOP.",
    "A missing match calls for STOP.",
    "If no record qualifies, respond with STOP.",
    "Return STOP on a miss.",
    "For a missing entry I want STOP.",
)


def cohorts():
    old = echo_cases.cohorts()
    seen = {t.request for batch in old.values() for t in batch}
    tasks = []
    pools = {}
    for seed in SEEDS:
        plan = list(product(FAMILIES["grids"], (False, True))) * 25
        random.Random(seed).shuffle(plan)
        for i, (family, missing) in enumerate(plan):
            rng = random.Random(f"profile-records-1/{seed}/{i}")
            record = rng.randrange(3) * 4 + (3 if missing else rng.randrange(3))
            t = example(family, record, rng.randrange(10**10, 10**11))
            question = t.request.partition("?")[0] + "?"
            if question not in pools:
                pool = list(product(POSITIVE, NEGATIVE, (True, False)))
                random.Random(f"profile-surface-1/{question}").shuffle(pool)
                pools[question] = pool
            yes, no, reverse = pools[question].pop()
            prompt = " ".join((question, no, yes) if reverse else (question, yes, no))
            new = replace(t, key=f"profile-{seed}-{i:03}", request=prompt)
            where = arguments(new, "lookclient")["where"]
            hits = [r["id"] for r in t.rows if all(r[k] == v for k, v in where.items())]
            if (
                prompt in seen
                or hits != ([t.expected.ref] if t.expected.ref else [])
                or bool(hits) == missing
            ):
                raise ValueError("repeated prompt or discordant reference")
            seen.add(prompt)
            tasks.append(new)
    return {"new": tasks}


def manifest(groups):
    return finish_cases.manifest(groups) | dict(
        arms=list(ARMS), seed=ORDER, echo=finish_cases.SYSTEM_ECHO
    )


def sequence(groups):
    for t, a, rep, pos in schedule(groups["new"], ARMS, ORDER, 1):
        yield t, dict(group="new", task_id=t.key, arm=a, rep=rep, pos=pos)
