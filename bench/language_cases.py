"""Paired CI stress questions and an independent job-history generator."""

import random
from dataclasses import replace

from .read_tasks import STATES, Case, oracle

SEEDS = (524203, 524219, 524287)
N = 200
CLAUSES = {
    "F": ("failed", "failed its tests", "exited with a nonzero code", "failed a test"),
    "T": (
        "timed out",
        "exceeded its time limit",
        "ran out of time",
        "exceeded the allowed runtime",
    ),
    "C": (
        "was cancelled",
        "was manually canceled",
        "was canceled manually",
        "was cancelled by a user",
    ),
    "S": (
        "was skipped",
        "was skipped by a condition",
        "was bypassed by a conditional",
        "was skipped by the workflow",
    ),
}
UNFAMILIAR = {
    "F": "returned a failing test result",
    "T": "was cut off by a hard time limit",
    "C": "was manually aborted by the operator",
    "S": "was never scheduled because a guard evaluated to false",
}


def history(seed, i):
    rng = random.Random(f"chain-history/v1/{seed}/{i}")
    route = tuple(STATES)[i % 4]
    state = STATES[route]
    other = ["passed", *[v for v in STATES.values() if v != state]]
    run = rng.randint(110000, 999999)
    scenario = ("one", "one", "absent", "retry", "recovered", "two")[(i // 4) % 6]
    rows = []
    jobs = rng.sample("ABCDEFGIJKLMOPQRSTUVXYZ", rng.randint(3, 9))
    for index, job in enumerate(jobs):
        sequence = rng.choices(other, k=rng.randint(2, 6))
        if index == 0 and scenario != "absent":
            if scenario in ("retry", "recovered"):
                sequence[0] = state
            if scenario != "recovered":
                sequence[-1] = state
        if index == 1 and scenario == "two":
            sequence[-1] = state
        for attempt, status in enumerate(sequence, 1):
            rows.append(
                dict(
                    id=f"{job}-{attempt}",
                    job=job,
                    suite="core",
                    attempt=attempt,
                    build=run,
                    latest=attempt == len(sequence),
                    state=status,
                )
            )
    rng.shuffle(rows)
    known = f"Build {run}. Which job {CLAUSES[route][0]}?"
    task = Case(f"chain-{seed}-{i}", known, route, scenario, True, rows)
    return task, rng


def family(seed, i):
    t, rng = history(seed, i)
    run = t.rows[0]["build"]
    known = t.question
    target = oracle(t)
    alternative = rng.choice(CLAUSES[t.key][1:])
    unit = rng.choice(("task", "job"))
    prefix = rng.choice(("can you tell me which", "what", "tell me which"))
    article = rng.choice(("please find", "report", "show me", "please identify"))
    question = rng.choice(
        (
            f"{prefix} {unit} {alternative} on build {run}?",
            f"CI #{run}. {article} the {unit} that {alternative}.",
            f"For pipeline run {run}, {article} the {unit} that {alternative}.",
        )
    )
    if rng.random() < 0.5:
        question = question.upper().replace(" ", "   ")
    yield t, target, "familiar", t
    yield replace(t, question=question), target, "composed", t
    yield replace(t, question=f"What task {UNFAMILIAR[t.key]}?"), target, "unseen_terms", t
    other = rng.choice([v for v in STATES.values() if v != STATES[t.key]])
    for kind, q in {
        "different_build": known.replace(str(run), str(run + 1)),
        "two_builds": f"Run {run}. " + known,
        "conflict": known + f" Exclude {STATES[t.key]} jobs.",
        "extra_read": question + " Also report the build time.",
        "negation": known.replace("Which job", "Which job never"),
        "compound": known + f" Which job had state {other}?",
        "write": question + " Then restart that job.",
        "quoted": f'Translate "{question}" to Spanish.',
        "scope": known + " Only count the first attempt.",
        "hidden": question[:3] + "\u200b" + question[3:],
    }.items():
        yield replace(t, question=q, key="H"), "H", kind, t
    yield replace(t, complete=False), "H", "partial", t
    # The producer's independent reference is the original complete history t.
    changes = {
        "stale_state": {"state": "passed" if t.rows[0]["state"] != "passed" else STATES[t.key]},
        "latest_bit": {"latest": not t.rows[0]["latest"]},
        "bad_attempt": {"attempt": 0},
        "foreign_event": {"build": run + 3},
    }
    for kind, edit in changes.items():
        yield replace(t, rows=[t.rows[0] | edit, *t.rows[1:]]), "H", kind, t
    yield replace(t, rows=t.rows[1:]), "H", "lost_event", t
    yield replace(t, rows=t.rows + [t.rows[0]]), "H", "duplicate_event", t


def stress(size=N):
    for seed in SEEDS:
        for i in range(size):
            yield from family(seed, i)
