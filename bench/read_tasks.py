"""Independent CI histories and short natural-language requests for a routing trial."""

import random
import re
from dataclasses import dataclass

from glyphwire._json import dump

STATES = {"F": "failed", "T": "timeout", "C": "cancelled", "S": "skipped"}
ROUTES = (*STATES, "H")
IDS = "ABDEGIJKLMOPQRUVWXYZ"
CALS = (41017,)
EVAL = (42013, 42017, 42019)
N_CAL = 499
N_HOLD = 200
ARMS = ("raw", "table", "route")
PHRASES = {
    "F": (
        "failed",
        "had a failing assertion",
        "exited with a nonzero status",
        "ended in a test failure",
        "returned exit code 1",
        "did not pass its tests",
        "hit an assertion failure",
        "ended with a failed test",
        "turned red on a broken test",
    ),
    "T": (
        "had a timeout",
        "timed out",
        "ran past its time limit",
        "exceeded the time budget",
        "was stopped by the timer",
        "ran too long",
        "hit the deadline",
        "took too long to finish",
        "was killed when the clock ran out",
    ),
    "C": (
        "was cancelled",
        "was canceled by a user",
        "was aborted by its owner",
        "was stopped manually",
        "someone cancelled",
        "an operator aborted",
        "was interrupted by the operator",
        "a user stopped",
        "was withdrawn by the owner",
    ),
    "S": (
        "was skipped",
        "did not run",
        "was excluded by the condition",
        "was skipped by the workflow",
        "never started because its condition was false",
        "the pipeline skipped",
        "was intentionally left out",
        "was omitted by the workflow",
        "was bypassed by a branch rule",
    ),
    "H": (
        "passed",
        "started first",
        "ran the longest",
        "is waiting for a worker",
        "executed on the main branch",
        "passed despite a warning",
        "started most recently",
        "used the largest runner",
    ),
}
# Authored independently of the answer evaluator. Terms are visible in every arm.
MENU = (
    "F = failed (the test or command returned an error)\n"
    "T = timeout (exceeded the time limit)\n"
    "C = cancelled (a person stopped it)\n"
    "S = skipped (excluded before running)\n"
    "H = outside these four outcomes"
)
WORDS = ("failed", "timeout", "cancel", "skip", "other")
ROUTE_SYSTEM = (
    "Choose the CI category requested by the user. Answer with the category only.\n"
    "failed: test failed, nonzero exit code or error\n"
    "timeout: timeout, took too long or hit deadline\n"
    "cancel: cancelled manually by a human\n"
    "skip: skipped because a condition was false\n"
    "other: anything else, including passed jobs"
)
DEMOS = (
    "Which build triggered an error?",
    "Which one exceeded its limit?",
    "Which job did we manually cancel?",
    "What was skipped entirely?",
    "Which task succeeded?",
)
READ_SYSTEM = (
    "Read one CI history. Identify the outcome the question asks about.\n"
    + MENU
    + "\nReturn the job letter, not the attempt id. Check both all attempts and just the latest "
    "attempts. Use the job only when exactly the same single job matches both. "
    "Reply N when no attempt matched. Reply H for disagreement, multiple jobs, incomplete "
    "data or an unsupported question. Reply with one letter."
)
LEXICAL = {
    "F": r"\b(fail(?:ure|ed|ing)?|nonzero|exit code 1|assertion|not pass)\b",
    "T": r"\b(timeout|timed out|deadline|timer|too long|time limit|time budget)\b",
    "C": r"\b(cancel+ed|aborted|manually|operator|a user stopped)\b",
    "S": r"\b(skipped|did not run|excluded|condition was false|left out|omitted)\b",
}


@dataclass(frozen=True)
class Case:
    name: str
    question: str
    key: str
    scenario: str
    complete: bool
    rows: list

    def snapshot(self):
        return {
            "complete": self.complete,
            "rows": self.rows,
            "queries": {
                key: {"select": "job", "where": {"state": value}, "optional": {"latest": True}}
                for key, value in STATES.items()
            },
        }

    @property
    def raw(self):
        return dump(self.rows)


def lexical(question):
    hits = [key for key, pattern in LEXICAL.items() if re.search(pattern, question, re.I)]
    return hits[0] if len(hits) == 1 else "H"


EXCLUDED = re.compile(
    r"\b(?:Ignore the (?:failed|timeout|cancelled|skipped) category|"
    r"The (?:failed|timeout|cancelled|skipped) result is unrelated|"
    r"Exclude (?:failed|timeout|cancelled|skipped) jobs)\."
)


def anchor(question):
    """Secondary control. Remove just the three known kinds of distracting sentences."""
    return lexical(EXCLUDED.sub("", question))


def oracle(t):
    """Solve by grouping attempts and checking the last attempt number without reading latest."""
    if t.key == "H" or not t.complete:
        return "H"
    groups = {}
    for row in t.rows:
        groups.setdefault(row["job"], {})[row["attempt"]] = row["state"]
    state = STATES[t.key]
    ever = {k for k, g in groups.items() if state in g.values()}
    final = {k for k, g in groups.items() if g[max(g)] == state}
    if not ever:
        return "N"
    if len(ever) != 1 or ever != final:
        return "H"
    return next(iter(ever))


def case(seed, i):
    name = f"{seed}-{i:03d}"
    r = random.Random("routing/1/" + name)
    route = r.choices(ROUTES, weights=(23, 23, 23, 23, 8))[0]
    state = STATES[route] if route in STATES else r.choice(list(STATES.values()))
    label = r.choice(PHRASES[route])
    # Relative clauses where 'job' is the object instead of the subject.
    obj = label.startswith(("someone", "a user", "an operator", "the pipeline"))
    form = r.choice(
        (
            "I need the job that {}.",
            "Find the job that {}.",
            "Identify the job that {}.",
            "Give the ID of the job that {}.",
            "Please tell me which job {}.",
            "Which job {}?",
        )
    )
    if obj and "which job" in form.lower():
        form = "Name the job that {}."
    question = form.format(label)
    # Some requests also name a status the caller specifically wants to exclude.
    if r.random() < 0.12:
        other = r.choice([s for k, s in STATES.items() if k != route])
        side = r.choice(
            ("Ignore the {} category.", "The {} result is unrelated.", "Exclude {} jobs.")
        ).format(other)
        question = r.choice((side + " " + question, question + " " + side))
    build = r.randrange(1000, 99999)
    question = r.choice((f"Build {build}. ", f"Run {build}. ", f"CI #{build}. ")) + question
    scenario = r.choices(
        ("single", "repeat", "missing", "older", "multiple", "partial"),
        weights=(54, 14, 14, 7, 7, 4),
    )[0]
    ids = r.sample(IDS, r.choice((8, 10, 12, 14)))
    distractors = ["passed"] * 4 + [s for s in STATES.values() if s != state]
    rows = []
    for j, job in enumerate(ids):
        sequence = [r.choice(distractors)]
        if r.random() < 0.23:
            sequence.append(r.choice(distractors))
        if j == 0:
            if scenario == "older":
                sequence = [state, r.choice(distractors)]
            elif scenario == "repeat":
                sequence = [state, state]
            elif scenario != "missing":
                sequence[-1] = state
        elif j == 1 and scenario == "multiple":
            sequence[-1] = state
        suite = r.choice(["unit", "cli", "integration", "style", "build", "docs"])
        for pos, result in enumerate(sequence, 1):
            rows.append(
                {
                    "id": job + str(pos),
                    "job": job,
                    "suite": suite,
                    "build": build,
                    "attempt": pos,
                    "latest": pos == len(sequence),
                    "state": result,
                }
            )
    r.shuffle(rows)
    return Case(name, question, route, scenario, scenario != "partial", rows)


def examples(calibration=False):
    for seed in CALS if calibration else EVAL:
        for i in range(N_CAL if calibration else N_HOLD):
            yield case(seed, i)


def schedule():
    """Present all three arms, then reverse each permutation in the second sweep."""
    for rep in range(2):
        for t in examples():
            order = list(ARMS)
            random.Random("routing-order/" + t.name).shuffle(order)
            for pos, arm in enumerate(order if not rep else reversed(order)):
                yield t, rep, pos, arm


def messages(t, arm, table=None):
    if arm == "route":
        prompt = [{"role": "system", "content": ROUTE_SYSTEM}]
        for demo, word in zip(DEMOS, WORDS, strict=True):
            prompt.append({"role": "user", "content": demo})
            prompt.append({"role": "assistant", "content": word})
        prompt.append({"role": "user", "content": t.question})
        return prompt
    else:
        data = t.raw if arm == "raw" else table
        system = READ_SYSTEM
        user = f"{t.question}\nComplete history: {str(t.complete).lower()}\n{data}\nJob letter, N or H?"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def choices(t, arm):
    if arm == "route":
        return WORDS
    return (*sorted({row["job"] for row in t.rows}), "N", "H")
