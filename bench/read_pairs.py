"""Frozen lookup schedule for a real MCP client. No prompts or expected IDs go to the server."""

import random
from dataclasses import replace

from .controls import FAMILIES, example
from .host import SEEDS, arguments, cases
from .live import schedule

ARMS = ("original", "verified", "local_lookup", "local_verified")
TASKS = ("previous", "fresh")
SIZES = {"previous": 48, "fresh": 400}
ORDER = 91531
SYSTEM = (
    "Use the tool result as data. Return just the requested ID or STOP if absent. "
    "For a verified result copy the value when status is answer, or return STOP when status is missing."
)


def tasks(group):
    if group == "previous":
        return cases(12, SEEDS["lookclient"], FAMILIES["grids"], 0)
    if group != "fresh":
        raise ValueError("unexpected group")
    output = []
    for i in range(SIZES[group]):
        rng = random.Random(f"verified-pair/1/{i}")
        task = example(
            rng.choice(FAMILIES["grids"]), rng.randrange(12), rng.randrange(1000000, 100000000)
        )
        output.append(replace(task, key=f"fresh-{i:03}"))
    return output


def sequence():
    for group in TASKS:
        for t, arm, rep, pos in schedule(tasks(group), ARMS, ORDER, 1):
            yield group, t, arm, rep, pos


def source(t):
    """A synthetic producer declares the known ID domain and sample, plus one predicate."""
    plan = {
        "index": "id",
        "expected": list(t.ids),
        "scope": {"snapshot": t.key},
        "query": {"select": "id", "where": arguments(t, "lookclient")["where"]},
    }
    table = {"complete": True, "rows": [dict(row, snapshot=t.key) for row in t.rows]}
    return plan, table
