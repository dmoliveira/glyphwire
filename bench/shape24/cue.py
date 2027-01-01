"""Selected diagnostic after seeing a repeated bracket/marker failure."""

import sys
from pathlib import Path

from glyphwire._json import dump

from ..fallback.ledger import require
from .grade import grade, scored
from .report import compare, total
from .study import identity, jobs, live, old

CUE = "For an already bracketed optional label, append the deprecation marker after the closing bracket without wrapping again."


def plan(m):
    meta, prompt, system, dev, spec = next(
        j for j in jobs(m) if j[0]["task"] == "argument,digits" and j[0]["arm"] == "array"
    )
    example = old.DATA["argument"][0]
    require(prompt.count(example) == 1, "issue")
    for block in range(2):
        for pos in range(2):
            cue = bool((m + block + pos) % 2)
            p = prompt.replace(example, example + " " + CUE) if cue else prompt
            yield (
                meta | dict(block=block, cue=cue, binding=identity(dump([system, dev, p, spec]))),
                p,
                system,
                dev,
                spec,
            )


def summary(root):
    by = {False: [], True: []}
    for r in scored(root, plan):
        by[r["cue"]].append(r | dict(task=r["task"] + str(r["block"])))
    return dict(
        baseline=total(by[False]), cue=total(by[True]), comparison=compare(by[False], by[True])
    )


if __name__ == "__main__":
    action, dest = sys.argv[1:3]
    root = Path(dest)
    if action == "live":
        for m in range(2):
            live(root, m, plan)
    elif action == "grade":
        grade(root, "--watch" in sys.argv, plan)
    elif action == "report":
        print(dump(summary(root)))
