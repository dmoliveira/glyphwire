"""Independent, fully enumerated reference for registered read tests."""

import itertools
import random
from dataclasses import dataclass

SEEDS = (31013, 31019, 31033)
PER_SEED = 4000


@dataclass
class Example:
    name: str
    kind: str
    frame: dict
    valid: bool


def cases(seeds=SEEDS, size=PER_SEED):
    """Use one fresh pseudo-random stream per example, including the scenario draw."""
    for seed in seeds:
        for i in range(size):
            name = f"{seed}-{i:04d}"
            r = random.Random("snapshots/1/" + name)
            keys = ["latest", "required", "tracked", "linux", "ci", "unit", "main", "stable"]
            scope = r.sample(keys, r.choice([0, 1, 1, 2, 2, 3, 4, 5, 6, 7, 8]))
            mode = r.choice(("one", "one", "one", "set", "count"))
            attr, wanted, other = r.choice(
                [
                    ("result", "failed", "passed"),
                    ("status", 429, 200),
                    ("active", True, False),
                ]
            )
            n = r.randint(3, 19)
            ids = r.sample(range(1000, 99999), n)
            if r.getrandbits(1):
                ids = [f"job-{value}" for value in ids]
            rows = []
            for key in ids:
                flags = {k: bool(r.getrandbits(1)) for k in scope}
                rows.append(dict(id=key, **{attr: other}, **flags))
            query = {
                "select": "id",
                "where": {attr: wanted},
                "optional": dict.fromkeys(scope, True),
                "mode": mode,
            }
            kind = r.choice(
                (
                    "single",
                    "single",
                    "repeat",
                    "repeat",
                    "older",
                    "absent",
                    "absent",
                    "many",
                    "conflict",
                    "conflict",
                    "independent",
                    "independent",
                    "partial",
                    "malformed",
                )
            )
            if kind == "independent":
                for row in rows:
                    if r.random() < 0.15:
                        row[attr] = wanted
                    if r.random() < 0.2:
                        row["id"] = r.choice(ids)
            elif kind != "absent":
                rows[0].update({attr: wanted, **query["optional"]})
                if kind in ("repeat", "conflict", "many", "older"):
                    rows[1].update({attr: wanted, **query["optional"]})
                    if kind in ("repeat", "older"):
                        rows[1]["id"] = rows[0]["id"]
                    if scope and kind != "many":
                        rows[1][r.choice(scope)] = False
                    if kind == "older":
                        rows[0][attr] = other
            r.shuffle(rows)
            if kind == "malformed":
                row = r.choice(rows)
                key = r.choice(["id", attr, *scope])
                fault = r.choice(["missing", "coercion", "float", "null"])
                if fault == "missing":
                    del row[key]
                elif fault == "coercion":
                    row[key] = 1 if type(row[key]) is not int else True
                else:
                    row[key] = 1.0 if fault == "float" else None
            frame = {"complete": kind != "partial", "rows": rows, "query": query}
            yield Example(name, kind, frame, kind not in ("partial", "malformed"))


def render(ids, mode):
    if mode == "one":
        if len(ids) > 1:
            return None
        if not ids:
            return {"status": "missing"}
        return {"status": "answer", "value": next(iter(ids))}
    return {"status": "answer", "value": len(ids) if mode == "count" else sorted(ids)}


def interpretations(frame):
    """Run each subset literally. No calls into the implementation under test."""
    q = frame["query"]
    variants = list(q.get("optional", {}).items())
    for size in range(len(variants) + 1):
        for subset in itertools.combinations(variants, size):
            terms = set(q["where"].items()).union(subset)
            yield frozenset(
                row[q["select"]] for row in frame["rows"] if terms.issubset(row.items())
            )


def reference(case):
    if not case.valid:
        return None, None, None, 0
    choices = list(interpretations(case.frame))
    mode = case.frame["query"]["mode"]
    expected = render(choices[0], mode) if len(set(choices)) == 1 else None
    return expected, render(choices[0], mode), render(choices[-1], mode), len(choices)


def false_contracts():
    """Counterexamples. Here even a typed, well-formed caller can be wrong."""
    rows = [
        {"job": "A", "state": "failed", "latest": False},
        {"job": "B", "state": "passed", "latest": True},
    ]
    q = {"select": "job", "where": {"state": "failed"}}
    return [
        (
            "omitted page",
            {"complete": True, "rows": rows[1:], "query": q},
            {"status": "answer", "value": "A"},
        ),
        (
            "omitted latest constraint",
            {"complete": True, "rows": rows, "query": q},
            {"status": "missing"},
        ),
        (
            "substituted question",
            {"complete": True, "rows": rows, "query": {**q, "where": {"state": "passed"}}},
            {"status": "answer", "value": "A"},
        ),
    ]
