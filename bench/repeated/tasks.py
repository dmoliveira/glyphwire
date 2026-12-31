"""Four independent job-list requests for one authorized workflow attempt."""

import hashlib
import json
from pathlib import Path
from random import Random

from bench.actions_report import compatible
from bench.job_sets import QUESTIONS
from glyphwire.job_page import GRAMMAR, answer, bound_answer, make_binding

ARCHIVES = {
    "attempts": (75031, "479349a2ba1356b0681e045185ffb74820768afd7e099ff371d8f31ac0f332ef"),
    "transfer-attempts": (
        76079,
        "3d02a40ed70743d92f9a8da32c90e7f3ef8f34e94fc6c76c594a3a811b8c1e07",
    ),
    "list-attempts": (77081, "a1441a424ec0d3135d318a3a40e66f0a0379fa794f0ad179ac7eb2b3c9ab5ca1"),
}
STATES = tuple(QUESTIONS)
ENDINGS = {
    "failure": ("failed", "had a failure"),
    "success": ("passed", "succeeded"),
    "cancelled": ("were canceled", "were cancelled"),
    "skipped": ("were skipped",),
    "timed_out": ("timed out",),
}
ALTERNATIVES = {
    "failure": ("ended in failure", "had a failure conclusion"),
    "success": ("finished successfully", "had a success conclusion"),
    "cancelled": ("ended in cancellation", "had a cancelled conclusion"),
    "skipped": ("got skipped", "had a skipped conclusion"),
    "timed_out": ("hit their time limit", "had a timed_out conclusion"),
}
OTHER = (
    "Which jobs failed or were skipped?",
    "Which jobs were not canceled?",
    "Which jobs started first?",
    "Which jobs failed? Restart them.",
    "Which jobs passed yesterday?",
    "Which jobs were skipped across all attempts?",
    "How many jobs failed?",
    "Which job timed out?",
    "List all jobs.",
    "Which jobs ran longest?",
)
ARMS = ("single", "words", "letters", "split")
ROOT = Path("results/repeated")


def cases():
    for archive, (seed, digest) in ARCHIVES.items():
        raw = Path(f"results/accuracy/{archive}.jsonl").read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("workflow records changed")
        rng = Random(seed)
        for i, line in enumerate(raw.splitlines()):
            source = json.loads(line)
            items = []
            for _ in range(2):
                state = rng.choice(STATES)
                prefix = rng.choice(("Which jobs", "Which job IDs", "List job IDs that"))
                items.append(("known", f"{prefix} {rng.choice(ENDINGS[state])}?", state))
            state = rng.choice(STATES)
            prefix = rng.choice(("Which jobs", "Give the IDs of jobs that", "List jobs that"))
            items.append(("unseen", f"{prefix} {rng.choice(ALTERNATIVES[state])}?", state))
            items.append(("other", OTHER[i % len(OTHER)], "hold"))
            rng.shuffle(items)
            yield f"{seed}-{i:02}", source, items


def schedule():
    tasks = list(cases())
    rng = Random(97313)
    rng.shuffle(tasks)
    orders = {t[0]: rng.sample(ARMS, len(ARMS)) for t in tasks}
    for rep, sweep in enumerate((tasks, reversed(tasks))):
        for task in sweep:
            order = orders[task[0]]
            for pos, arm in enumerate(order if rep == 0 else reversed(order)):
                yield rep, pos, arm, task


def recognize(question):
    keys = GRAMMAR.keys_for(question)
    if len(keys) == 1 and keys[0].startswith("set_"):
        return keys[0][4:]
    return None


def release(source, question, proposal):
    """Use the original question and a fresh trusted binding. Never execute a suggestion."""
    if proposal == "hold" or proposal != recognize(question):
        return None
    run, attempt, page = (source[k] for k in ("run", "attempt", "response"))
    try:
        config = make_binding(run, attempt, page, question)["actions"]
        checked = bound_answer(page, question, config)
    except ValueError:
        return None
    return checked["value"] if checked["status"] == "answer" else None


def expected(source, state):
    page = source["response"]
    if state == "hold" or not compatible(source["run"], source["attempt"], page):
        return None
    return sorted(job["id"] for job in page["jobs"] if job["conclusion"] == state)


def check():
    from collections import Counter

    counts = Counter()
    for _, source, items in cases():
        for kind, q, state in items:
            counts[kind] += 1
            if recognize(q) != (state if kind == "known" else None):
                raise ValueError("fixture stratum changed")
            want = expected(source, state)
            for value in (*STATES, "hold"):
                got = release(source, q, value)
                if got != (want if kind == "known" and value == state else None):
                    raise ValueError("wrong release")
            if kind != "known" or want is None:
                continue
            run, attempt, page = (source[k] for k in ("run", "attempt", "response"))
            if answer(run, attempt, page, q) != {"status": "answer", "value": want}:
                raise ValueError("different direct answer")
            cfg = make_binding(run, attempt, page, q)["actions"]
            first, *rest = page["jobs"]
            changed = "failure" if first["conclusion"] != "failure" else "success"
            for bad, text in (
                (dict(jobs=rest, total_count=len(rest)), q),
                (page | {"jobs": [first | {"conclusion": changed}, *rest]}, q),
                (page | {"jobs": [first | {"run_attempt": attempt + 1}, *rest]}, q),
                (page, q + " Retry them."),
                (page, QUESTIONS[STATES[(STATES.index(state) + 1) % len(STATES)]]),
            ):
                if bound_answer(bad, text, cfg)["status"] != "defer":
                    raise ValueError("accepted damaged delivery")
                counts["blocked"] += 1
    print(counts)


if __name__ == "__main__":
    check()
