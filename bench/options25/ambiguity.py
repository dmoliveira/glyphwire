"""Check whether the example and controls determine the intended policy."""

import json
import sys
from itertools import permutations, product

from .cases import OUT, TASKS, TEXTS, details, require, tests


def evaluate(kind, ordered, enabled, text):
    if kind == "pick":
        return next((s for s in ordered if s in enabled), text)
    for step in ordered:
        if step not in enabled:
            continue
        text = {
            "tag": "id:" + text,
            "brackets": "[" + text + "]",
            "quote": '"' + text + '"',
            "reverse": text[::-1],
        }[step]
    return text


def consistent_orders(k):
    kind, order, _, _, args = details(k)
    rows = tests(k)
    scenarios = [
        (text, {name for name, x in zip(args, bits, strict=True) if x})
        for text in TEXTS
        for bits in product((False, True), repeat=3)
    ]
    matches = {}
    for sequence in permutations(order):
        answers = [repr(evaluate(kind, sequence, flags, text)) for text, flags in scenarios]
        errors = [
            i for i, (r, a) in enumerate(zip(rows, answers, strict=True)) if r["want"][1] != a
        ]
        if any(rows[i]["group"] != "interaction" for i in errors):
            continue
        matches[">".join(sequence)] = dict(errors=errors, answers=answers)
    require(
        len(matches) >= 3 and len({tuple(m["answers"]) for m in matches.values()}) >= 2,
        "indistinguishable orders",
    )
    require(not matches[">".join(order)]["errors"], "oracle mismatch")
    return matches


def alternatives(k):
    matches = consistent_orders(k)
    return dict(
        distinct=len({tuple(m["answers"]) for m in matches.values()}),
        mismatches={k: v["errors"] for k, v in matches.items()},
    )


if __name__ == "__main__":
    data = {k: alternatives(k) for k in TASKS}
    path = OUT / "ambiguity.json"
    if "--check" in sys.argv:
        require(json.loads(path.read_text()) == data, "ambiguity drift")
    else:
        path.write_text(json.dumps(data, indent=2) + "\n")
