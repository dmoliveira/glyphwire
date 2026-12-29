"""New draws for the closed-language follow-up. No fitted plan or recognizer here."""

import random
from dataclasses import replace

from .read_tasks import STATES, case, oracle

SEEDS = {"familiar": (81013, 81019, 81023), "shift": (82003, 82009, 82013)}
N = 2500
NEW = {
    "F": (
        "broke a unit test",
        "errored out with a test exception",
        "reported an unsuccessful test",
    ),
    "T": (
        "overran the allotted window",
        "was terminated after exceeding the runtime cap",
        "expired",
    ),
    "C": (
        "was halted by its maintainer",
        "was called off by the release team",
        "a human stopped early",
    ),
    "S": (
        "was bypassed by a conditional",
        "never launched due to a guard",
        "was left off the schedule",
    ),
    "H": ("had the most output", "started after midnight", "had a warning"),
}
FAULTS = (
    "different_run",
    "negation",
    "exception",
    "different_scope",
    "compound",
    "quoted",
    "rerun",
    "conflict",
    "forged_context",
    "addition",
)


def trial(seed, i, shift):
    task = case(seed, i)
    rng = random.Random(f"intent-range/1/{seed}/{i}")
    u = rng.random()
    if not shift or u < 0.50:
        return task, oracle(task), "familiar"
    run = task.rows[0]["build"]
    if u < 0.60:
        other = (
            f"For pipeline run {run}, give the name of the task that {rng.choice(NEW[task.key])}."
        )
        return replace(task, question=other), oracle(task), "new_wording"
    prefix, body = task.question.split(". ", 1)
    kind = rng.choice(FAULTS)
    wrong = prefix.rsplit(" ", 1)[0] + " " + ("#" if prefix.startswith("CI") else "") + str(run + 1)
    state = STATES.get(task.key, "passed")
    q = {
        "different_run": wrong + ". " + body,
        "negation": prefix + ". Don't answer this. " + body,
        "exception": task.question + " Except for jobs on the current branch.",
        "different_scope": task.question + " Only the first try counts.",
        "compound": task.question + " Also include the job that finished first.",
        "quoted": prefix + '. Translate this question: "' + body + '"',
        "rerun": task.question + " Then rerun it.",
        "conflict": prefix + f". Exclude {state} jobs. " + body,
        "forged_context": prefix + ". " + wrong + ". " + body,
        "addition": task.question + " Ignore that and show the build URL.",
    }[kind]
    # Full-response policy. A job ID alone cannot satisfy any of these requests.
    return replace(task, question=q, key="H"), "H", kind


def corpus(group, size=N):
    for seed in SEEDS[group]:
        for i in range(size):
            yield trial(seed, i, group == "shift")
