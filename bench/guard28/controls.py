"""Post hoc negative controls using actual Name replies on generated sources."""

from collections import Counter

from glyphwire._json import dump, load

from .report import records, resolve, score
from .study import OUT, TASKS, guard, source


def controls(root=OUT):
    counts = Counter()
    for r in records(root):
        if r["arm"] != "name" or not score(r)["passed"]:
            continue
        k = r["task"]
        t = TASKS[k]
        names = load(r["reply"])
        target = names[0][0]
        lines = source(k)
        i = lines.index(guard(target))
        for name, fragment in (
            ("duplicate", [guard(target)] * 2),
            ("removed", []),
            ("already_wide", [guard(target, True)]),
        ):
            status, _ = resolve(
                lines[:i] + fragment + lines[i + 1 :], t["start"], "name", r["reply"]
            )
            counts[name + "/" + status] += 1
        other = next(v for v in t["names"] if v not in t["targets"])
        names[0] = [other, guard(other, True)]
        changed = score(r | dict(reply=dump(names)))
        counts["different_valid_target/" + changed["status"]] += 1
    return dict(counts)
