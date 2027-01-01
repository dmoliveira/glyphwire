"""Exhaust the edit vocabulary and stress three relations after inspecting survivors."""

import json
from itertools import permutations, product

from .cases import BUGS, check, source
from .study import ARMS, TASKS, Workspace

# Post-hoc, intentionally targeted. None of these checks informed an inference.
PROBES = ("_factor", "lookup", "_valid_value")


def relations(name):
    if name == "lookup":
        for seq in permutations((-1, 0, 1)):
            rows = [dict(id=f"r{i}", x=x) for i, x in enumerate(seq)]
            for i, x in enumerate(seq):
                yield [seq, x], (rows, {"x": x}), lambda result, i=i: result == f"r{i}"
    elif name == "_factor":
        ids = [str(i) for i in range(24)]
        for common, other in permutations(("A", "B", "C"), 2):
            for index in (0, 1, 12, 23):
                cells = [common] * 24
                cells[index] = other

                def restores(value, expected=cells):
                    if type(value) is dict:
                        value = [value["by_id"].get(k, value["default"]) for k in ids]
                    return value == expected

                yield [common, other, index], (ids, cells, len), restores
    elif name == "_valid_value":
        for length in range(1, 5):
            for seq in product((1, 2, 3), repeat=length):
                ordered = all(a < b for a, b in zip(seq, seq[1:], strict=False))
                yield seq, (list(seq),), lambda result, want=ordered: result is want


def witnesses(name, fn):
    seen = bad = 0
    example = None
    for case, args, correct in relations(name):
        seen += 1
        try:
            ok = correct(fn(*args))
        except Exception:
            ok = False
        if not ok:
            bad += 1
            if example is None:
                example = case
    return dict(probes=seen, failed=bad, example=example)


def inspect():
    table = {}
    for name in BUGS:
        s = source(name)
        original = witnesses(name, s.fn)
        if original["failed"]:
            raise ValueError("relation contradicted trusted original")
        rows = []
        for edit, (fn, body) in sorted(s.choices.items()):
            row = dict(
                edit=edit,
                exact=body == s.original,
                public_errors=len(check(name, fn, False)[1]),
                hidden_errors=len(check(name, fn, True)[1]),
            )
            if not row["public_errors"] and name in PROBES:
                row.update(witnesses(name, fn))
            rows.append(row)
        if sum(r["exact"] for r in rows) != 1:
            raise ValueError("missing original")
        table[name] = rows
    all_rows = sum(table.values(), [])
    green = [r for r in all_rows if not r["public_errors"]]
    hidden = [r for r in green if not r["hidden_errors"]]
    stress = [r for r in green if not r.get("failed")]
    # Count portfolios using independent single-function checks. There are
    # no cross-function test dependencies within a two-file fixture.
    bundles = {}
    for key, names in TASKS.items():
        portfolios = list(product(*(table[n] for n in names)))
        public = [p for p in portfolios if all(not v["public_errors"] for v in p)]
        bundles[key] = dict(
            all=len(portfolios),
            public=len(public),
            withheld=sum(all(not v["hidden_errors"] for v in p) for p in public),
            relations=sum(all(not v.get("failed") for v in p) for p in public),
            exact=sum(all(v["exact"] for v in p) for p in public),
        )
    return dict(
        variants=len(all_rows),
        green=len(green),
        also_hidden=len(hidden),
        also_relations=len(stress),
        exact=sum(r["exact"] for r in green),
        bundles=bundles,
        edits=table,
    )


def cost():
    from glyphwire.records import counter

    results = {}
    for encoding in ("o200k_base", "cl100k_base"):
        count = counter(encoding)
        totals = {}
        for key, names in TASKS.items():
            totals[key] = {arm: count(Workspace(dict(arm=arm), names).issue) for arm in ARMS[:2]}
        results[encoding] = dict(
            tasks=totals, **{a: sum(r[a] for r in totals.values()) for a in ARMS[:2]}
        )
    return results


if __name__ == "__main__":
    import sys

    if "--tokens" in sys.argv:
        print(json.dumps(cost(), indent=2))
    else:
        print(json.dumps(inspect(), indent=2))
