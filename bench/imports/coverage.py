"""Post-hoc eligibility audit. No inference or execution of source."""

import ast
import json
from collections import Counter
from functools import lru_cache

from .study import lookup, source


def audit(files):
    # Count each syntactic call once. A diagnostic may identify its exact
    # span or merely the starting line. Both still require a direct import.
    counts = {}
    resolve = lru_cache(maxsize=None)(lambda p, k: lookup(files, p, k))
    for path, text in sorted(files.items()):
        c = counts.setdefault(path.split("/")[0], Counter())
        c["modules"] += 1
        tree = ast.parse(text)
        imports = {
            a.name
            for n in tree.body
            if isinstance(n, ast.ImportFrom) and n.level == 1
            for a in n.names
            if not a.asname
        }
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
        occupied = Counter(i for n in calls for i in range(n.lineno, n.end_lineno + 1))
        for n in calls:
            c["calls"] += 1
            if not isinstance(n.func, ast.Name) or n.func.id not in imports:
                continue
            c["relative_name_calls"] += 1
            if not resolve(path, n.func.id):
                continue
            c["span_candidates"] += 1
            if occupied[n.lineno] == 1:
                c["line_candidates"] += 1
            if n.keywords:
                c["keyword_span_candidates"] += 1
                if occupied[n.lineno] == 1:
                    c["keyword_line_candidates"] += 1
    return counts


if __name__ == "__main__":
    print(json.dumps(audit(source()), indent=2))
