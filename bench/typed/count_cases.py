"""New count questions with deliberate variation in word order and specificity."""

FORMS = {
    "failure": ("failed", "failed"),
    "success": ("successful", "succeeded"),
    "skipped": ("skipped", "were skipped"),
    "cancelled": ("canceled", "were canceled"),
    "timed_out": ("timed-out", "timed out"),
}
FRAMES = {
    "adjective": (
        "How many {adj} jobs?",
        "Please count the {adj} jobs.",
        "Count {adj} jobs.",
        "Could you count all {adj} jobs?",
        "Give me the number of {adj} jobs.",
        "Show the number of all the {adj} jobs.",
        "Can you count {adj} jobs?",
        "Count the {adj} jobs, please.",
    ),
    "clause": (
        "Please count all jobs that {verb}.",
        "Could you count the jobs that {verb}?",
        "Give the number of jobs that {verb}.",
        "What is the number of jobs that {verb}?",
        "Can you count all the jobs that {verb}?",
        "Please count jobs that {verb}.",
        "Show the number of jobs that {verb}.",
        "Count the jobs which {verb}.",
    ),
    "indirect": (
        "What is the {adj} job count?",
        "How many of the jobs {verb}?",
        "I'd like a count of the jobs that {verb}.",
        "How many jobs were there that {verb}?",
        "What number of jobs {verb}?",
        "Tell me how many jobs {verb}.",
        "Can I get the count of {adj} jobs?",
        "How many jobs {verb} in this run?",
    ),
}


def positive():
    for group, templates in FRAMES.items():
        for template in templates:
            for state, (adj, verb) in FORMS.items():
                yield group, template.format(adj=adj, verb=verb), state


def mixed():
    for _, q, _ in positive():
        stem = q.rstrip(".?")
        yield "Do not " + q
        yield stem + " on the release branch?"
        yield stem + " yesterday?"
        yield stem + " and list their IDs."
        yield "Translate this sentence. " + q
        yield stem + " except the first one."
        yield q + " Restart them."
        yield q + "\u200b"
    for adj, verb in FORMS.values():
        yield f"Why do jobs sometimes report that they {verb}?"
        yield f"How many {adj} steps?"
        yield f"Give me the total for jobs that {verb}."
        yield f"Show the number of job IDs that {verb} last week."
