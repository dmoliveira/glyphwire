"""Frozen follow-up to status-to-letter mistakes. No tuning on the new draws."""

import random
from dataclasses import replace
from itertools import product

from . import finish_cases as prior
from .controls import FAMILIES, example
from .live import schedule

SEEDS = (373127, 373151, 373193)
ORDER = 373207
ARMS = ("copy", "reference", "echo", "direct")


FORMS = {
    "builds": (
        "Which job ID has a failed integration suite?",
        "Which job failed its integration suite?",
        "What is the ID of the job with a failed integration suite?",
        "Find the job whose integration suite failed.",
    ),
    "delivery": (
        "Which workload ID is in rollback?",
        "What is the ID of the workload at the rollback stage?",
        "Find the workload in rollback.",
        "Which workload has rollback as its stage?",
    ),
    "metrics": (
        "Which service ID returned status code 429?",
        "Find the service with status code 429.",
        "Which service returned a 429?",
        "What is the ID of the service reporting code 429?",
    ),
}
POSITIVE = (
    "Give just its letter.",
    "Return only the matching ID.",
    "I need only the letter.",
    "Just the ID, please.",
    "Use the single letter as your answer.",
    "If found, give the letter alone.",
    "Reply with the ID and no other text.",
    "For a match, output its one-letter ID.",
)
ABSENCE = (
    "If there is no match, use STOP.",
    "Use STOP for no match.",
    "If none match, return STOP.",
    "If absent, say STOP.",
    "When nothing matches, reply STOP.",
    "For an empty result, output STOP.",
    "No match means STOP.",
    "If you find nothing, respond with STOP.",
)


def wording(t, pools):
    # The host extracts the city from its original question. Do not move it.
    base = t.request.partition("?")[0] + "?" if t.family == "staff" else t.family
    if base not in pools:
        questions = FORMS.get(base, (base,))
        choices = list(product(questions, POSITIVE, ABSENCE, (False, True)))
        random.Random(f"echo-surface/1/{base}").shuffle(choices)
        pools[base] = choices
    query, hit, empty, flip = pools[base].pop()
    return " ".join((query, empty, hit) if flip else (query, hit, empty))


def cohorts():
    previous = prior.cohorts()
    fresh = []
    pools = {}
    for seed in SEEDS:
        families = list(FAMILIES["grids"]) * 50
        random.Random(f"echo-family/1/{seed}").shuffle(families)
        for i, family in enumerate(families):
            r = random.Random(f"echo-1/{seed}/{i}")
            t = example(family, r.randrange(12), r.randrange(10**9, 10**10))
            fresh.append(replace(t, key=f"letter-{seed}-{i:03}", request=wording(t, pools)))
    return {"regression": previous["regression"] + previous["new"], "new": fresh}


def manifest(groups):
    return prior.manifest(groups) | {
        "arms": list(ARMS),
        "seed": ORDER,
        "echo": prior.SYSTEM_ECHO,
        "regression": "one echo observation per earlier question",
    }


def sequence(groups):
    for t in groups["regression"]:
        yield t, dict(group="regression", task_id=t.key, arm="echo", rep=0, pos=0)
    for t, arm, rep, pos in schedule(groups["new"], ARMS, ORDER, 1):
        yield t, dict(group="new", task_id=t.key, arm=arm, rep=rep, pos=pos)
