"""Check field-level round trips and isolate first-attempt usage from retries."""

import json
from collections import Counter

from glyphwire._json import load

from .study import ARMS, OUT, PREFIX, TASKS, Job, options


def restore(text):
    body = text.removeprefix(PREFIX)
    if body.startswith("By file "):
        grouped = load(body.split(": ", 1)[1])
        return sorted([i, p, *rest] for p, rows in grouped.items() for i, *rest in rows)
    aliases = {}
    if body.startswith("Files "):
        key, body = body[6:].split(". [ID,", 1)
        aliases = load(key)
    return [[i, aliases.get(p, p), *rest] for i, p, *rest in load(body.split(": ", 1)[1])]


def check():
    counts = Counter()
    for t in TASKS:
        j = Job(t, "routed")
        for layout, text in options(j.pending):
            if restore(text) != j.pending:
                raise ValueError("round trip failed")
            counts[layout] += 1
    trials = [load(line) for line in (OUT / "trials.jsonl").read_text().splitlines()]
    lookup = {(r["task"], r["model"], r["arm"]): r for r in trials}
    if len(lookup) != 36 or len(trials) != 36:
        raise ValueError("missing trials")
    changed = []
    for (task, model, arm), r in lookup.items():
        if arm != "local":
            continue
        other = lookup[task, model, "routed"]
        if other["hash"] != r["hash"]:
            changed.append((task, model))

    def totals(arm, only_changed):
        first = [
            r["attempts"][0]
            for r in trials
            if r["arm"] == arm and (not only_changed or (r["task"], r["model"]) in changed)
        ]
        inputs = sum(sum(x for x, _ in a["steps"]) for a in first)
        outputs = sum(a["output"] for a in first)
        return dict(n=len(first), inputs=inputs, outputs=outputs, total=inputs + outputs)

    return dict(
        round_trips=counts,
        changed=changed,
        first={a: totals(a, False) for a in ARMS},
        first_changed={a: totals(a, True) for a in ARMS},
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
