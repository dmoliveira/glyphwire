"""Authored challenge fixtures. Never derive the labels or wording from recognizer code."""

from collections import Counter

from bench.repeated.check import FRESH, NEGATIVES
from bench.repeated.tasks import cases

# Independent test labels. Use consistent categories even where the answer is an empty list.
FORMS = {
    "failure": ("failed", "failed", "ended in failure"),
    "success": ("successful", "succeeded", "finished successfully"),
    "cancelled": ("canceled", "were canceled", "ended in cancellation"),
    "skipped": ("skipped", "were skipped", "got skipped"),
    "timed_out": ("timed-out", "timed out", "timed out"),
}
FRAMES = {
    "adjective": (
        "All {adj} job IDs, please.",
        "Show me all {adj} jobs.",
        "Please give the {adj} job IDs.",
        "Can you return the IDs of {adj} jobs?",
        "Get all the {adj} jobs.",
        "Please show {adj} jobs.",
        "Could you list all {adj} job IDs?",
        "Provide the {adj} job IDs.",
        "Could you please give me the IDs of the {adj} jobs?",
        "I need a list of {adj} job IDs.",
        "IDs of the {adj} jobs?",
        "Show IDs for all {adj} jobs.",
        "Can you show me all the {adj} job IDs?",
        "Return all the {adj} jobs.",
        "Please provide IDs for the {adj} jobs.",
    ),
    "relative": (
        "Show me all jobs that {verb}.",
        "List the job IDs that {verb}.",
        "Give me the IDs for jobs that {verb}.",
        "Please list all the jobs that {verb}.",
        "Can you show all jobs that {alt}?",
        "Could you please get the jobs that {verb}?",
        "Give all job IDs that {alt}.",
        "Please provide the job IDs that {verb}.",
        "Can you return all the jobs that {verb}?",
        "List the jobs which {verb}.",
        "Which of these jobs {verb}?",
        "Show me which jobs {verb}.",
        "Please give me all the jobs that {alt}.",
        "Please return the IDs of jobs that {verb}.",
        "Show the job IDs that {verb}.",
    ),
    "free": (
        "What are the IDs of all {adj} jobs?",
        "I need every job ID where the job {verb}.",
        "Give me every {adj} job's ID.",
        "The {adj} jobs — what are their IDs?",
        "Could I have a list of all jobs that {verb}?",
        "I'd like the IDs for the jobs that {verb}.",
        "What are the {adj} jobs' IDs?",
        "Every job that {verb}, by ID please.",
        "For each job that {verb}, give me its ID.",
        "Fetch the identifiers of {adj} jobs.",
        "Could you tell me which jobs {verb}?",
        "Which job identifiers correspond to jobs that {verb}?",
        "What jobs {verb}? IDs please.",
        "For the {adj} jobs, list their IDs.",
        "Name all the jobs that {verb} by ID.",
    ),
}


def normalized(q):
    return " ".join(q.lower().split()).rstrip("?.")


def previous():
    for _, _, items in cases():
        for _, q, s in items:
            yield q, s
    for state, questions in FRESH.items():
        for q in questions:
            yield q, state
    for q in NEGATIVES:
        yield q, "hold"


def positive():
    seen = {normalized(q) for q, _ in previous()}
    for group, frames in FRAMES.items():
        for i, frame in enumerate(frames):
            for state, (adj, verb, alt) in FORMS.items():
                question = frame.format(adj=adj, verb=verb, alt=alt)
                key = normalized(question)
                if key in seen:
                    raise ValueError("reused test question")
                seen.add(key)
                yield group, i, question, state


def negative():
    for _, _, q, _ in positive():
        stem = q.rstrip("?.")
        yield "action", q + " Retry those jobs."
        yield "negation", "Do not " + q
        yield "scope", stem + " from yesterday?"
        yield "exception", stem + " except for the documentation build."
        yield "translation", "Translate to French: " + q
        yield "invisible", q[:3] + "\u200b" + q[3:]
    for adj, verb, _ in FORMS.values():
        yield "one", f"Which job {verb}?"
        yield "count", f"How many {adj} jobs were there?"
        yield "cause", f"Why are there {adj} jobs?"
        yield "resource", f"List {adj} steps."
        yield "filter", f"List {adj} jobs in the UI tests."
        yield "artifact", f"Give me the logs of {adj} jobs."
        yield "multi", f"List {adj} jobs and all jobs with warnings."
        yield "status", f"Did any jobs {verb}?"
        yield "only", f"List only the first three {adj} jobs."
        yield "branch", f"Which jobs {verb} on main?"


if __name__ == "__main__":
    print(Counter(g for g, _, _, _ in positive()))
    print(Counter(g for g, _ in negative()))
