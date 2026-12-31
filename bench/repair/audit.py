"""Exhaustively check the standalone reducer on incomplete public test suites."""

from collections import Counter
from itertools import combinations

from glyphwire._json import dump

from .experiment import fixtures, rejected
from .reduce import reduce_matrix


def audit():
    totals = Counter()
    examples = {}
    for name, c in fixtures().items():
        ids = [dump(key) for key in c.edits]
        table = [
            dict(
                evidence=dump(row),
                current_pass=dump(row[1]) == dump(row[2]),
                passes=[key not in banned for key in c.edits],
            )
            for row, banned in zip(c.rows, rejected(c.edits, c.rows), strict=True)
        ]
        for n in range(1, len(table) + 1):
            for rows in combinations(table, n):
                result = reduce_matrix(dict(candidates=ids, tests=list(rows)))
                if all(r["current_pass"] for r in rows):
                    if result.get("reason") != "no failing test":
                        raise ValueError("incorrect repair for passing source")
                    totals["no_failure"] += 1
                    continue
                selected = [rows[i] for i in result["indices"]]

                def passing(tests, ids=ids):
                    return [k for i, k in enumerate(ids) if all(t["passes"][i] for t in tests)]

                if (
                    passing(rows) != result["survivors"]
                    or passing(selected) != passing(rows)
                    or all(r["current_pass"] for r in selected)
                ):
                    raise ValueError("changed public evidence")
                if (len(passing(rows)) == 1) != (result["status"] == "unique"):
                    raise ValueError("wrong decision")
                if result["status"] == "unique" and passing(rows) != [dump(c.reference)]:
                    raise ValueError("wrong unique result")
                totals[result["status"]] += 1
                if n == len(table):
                    examples[name] = result["indices"]
    return dict(subsets=dict(totals), selected=examples)


if __name__ == "__main__":
    print(dump(audit()))
