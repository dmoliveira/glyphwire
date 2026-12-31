"""Fresh wording draws with independent labels, including unsupported requests."""

from random import Random

from bench.actions_report import compatible
from bench.coverage.study import samples
from bench.repeated.tasks import cases

from .dispatch import HOLD, Read

SEEDS = (87011, 87041, 87071)
ARMS = ("words", "initials", "retry")
FORMS = {
    "failure": ("failed", "failed", "ended in failure"),
    "success": ("passed", "successful", "finished successfully"),
    "skipped": ("were skipped", "skipped", "got skipped"),
    "cancelled": ("were canceled", "cancelled", "ended in cancellation"),
    "timed_out": ("timed out", "timed-out", "had a timed_out conclusion"),
}
OUTSIDE = (
    "Which jobs {verb} on the release branch?",
    "Count jobs that {verb} yesterday.",
    "List all {adj} jobs and retry them.",
    "Give me the logs of the {adj} jobs.",
    "How many jobs {verb} on macOS?",
    "List {adj} jobs and any jobs with warnings.",
    "Which of the jobs that {verb} finished first?",
    "Explain why the jobs {verb}.",
    "Do not count jobs that {verb}.",
    "Which jobs {verb} in the previous run?",
)
LISTS = (
    "Show me the {adj} job IDs.",
    "Could you please provide all jobs that {verb}?",
    "Which job IDs {verb}?",
    "Please list all the {adj} jobs.",
    "Which jobs {alt}?",
    "I need every {adj} job's ID.",
)
COUNTS = (
    "How many jobs {verb}?",
    "Count jobs that {verb}.",
    "What is the number of {adj} jobs?",
    "Give me a total for the jobs that {verb}.",
    "How many jobs {alt}?",
    "Count all the {adj} jobs.",
)


def fixtures():
    pages = [row for _, row, _ in cases()] + samples()
    Random(40791).shuffle(pages)
    for k, seed in enumerate(SEEDS):
        order = Random(seed).sample(range(40), 40)
        for i, (state, (verb, adj, alt)) in enumerate(FORMS.items()):
            for j in range(8):
                if j < 3:
                    form = LISTS[(k * 3 + j) % 6]
                    target = Read("List", state)
                elif j < 6:
                    form = COUNTS[(k * 3 + j - 3) % 6]
                    target = Read("Count", state)
                else:
                    form = OUTSIDE[(k * 2 + j - 6 + i * 2) % len(OUTSIDE)]
                    target = HOLD
                question = form.format(verb=verb, adj=adj, alt=alt)
                yield f"{seed}-{i}-{j}", pages[k * 40 + order[i * 8 + j]], question, target


def expected(row, target):
    page = row["response"]
    if target == HOLD or not compatible(row["run"], row["attempt"], page):
        return None
    ids = sorted(job["id"] for job in page["jobs"] if job["conclusion"] == target.state)
    return ids if target.mode == "List" else len(ids)


def schedule():
    tasks = list(fixtures())
    rng = Random(32791)
    rng.shuffle(tasks)
    orders = {item[0]: rng.sample(ARMS, len(ARMS)) for item in tasks}
    for rep, order in enumerate((tasks, reversed(tasks))):
        for task in order:
            for pos, arm in enumerate(orders[task[0]][:: 1 if rep == 0 else -1]):
                yield rep, pos, arm, task
