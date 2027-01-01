"""Compare local decisions with a finite set oracle, independent of signature.bind."""

import ast
import json
from collections import Counter
from itertools import combinations

from ..focused.adapter import revision
from ..focused.preview import suggest
from ..focused.study import span
from .resolve import resolve


def subsets(names):
    for i in range(len(names) + 1):
        yield from combinations(names, i)


def sample(names, required, known, missing):
    params = ", ".join(k if k in required else k + "=None" for k in names)
    labels = (*known, *missing)
    args = ", ".join(f"{k}={i}" for i, k in enumerate(labels))
    path = "demo/main.py"
    caller = f"from .api import draw\ndraw({args})"
    files = {path: caller, "demo/api.py": f"def draw(*, {params}): pass"}
    return dict(
        result=dict(operation="restore_labels", kind="keyword", passed=False, path=path, line=2),
        files=files,
        version=revision(files),
        location=span(ast.parse(caller).body[1].value),
    )


def audit(limit=5):
    counts = Counter()
    for size in range(1, limit + 1):
        names = "abcde"[:size]
        for required in subsets(names):
            # Enumerate every complete valid keyword set from first principles.
            valid = [set(s) for s in subsets(names) if set(required) <= set(s)]
            for known in subsets(names):
                for missing in ((), ("unknown",), ("unknown", "other")):
                    if not known and not missing:
                        continue
                    packet = sample(names, required, known, missing)
                    got = resolve(**packet)
                    wanted = None
                    if len(missing) == 1:
                        legal = [
                            s - set(known)
                            for s in valid
                            if set(known) < s and len(s) == len(known) + 1
                        ]
                        if len(legal) == 1:
                            wanted = next(iter(legal[0]))
                        counts["unique" if wanted else "ambiguous" if legal else "impossible"] += 1
                        previous = suggest(**packet)
                        counts["previous_suggestions"] += int(bool(previous))
                    else:
                        counts["two_unknown" if missing else "no_unknown"] += 1
                    counts["cases"] += 1
                    if got:
                        counts["suggestions"] += 1
                        expected = packet["files"]["demo/main.py"].replace(
                            "unknown=", str(wanted) + "="
                        )
                        if got["restored"] != expected:
                            raise ValueError("wrong output bytes")
                    if (got["new"] if got else None) != wanted:
                        raise ValueError("oracle mismatch")
    return dict(counts)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
