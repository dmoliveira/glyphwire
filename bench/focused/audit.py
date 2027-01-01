"""Static cross-check on every eligible relative keyword call in both snapshots."""

import ast
import json
from collections import Counter
from functools import lru_cache

from ..imports.study import hint, lookup, source
from .adapter import attach, revision
from .study import span


def audit(files):
    results = []
    resolve = lru_cache(maxsize=None)(lambda p, k: lookup(files, p, k))
    for path, text in sorted(files.items()):
        tree = ast.parse(text)
        imports = {
            a.name
            for n in tree.body
            if isinstance(n, ast.ImportFrom) and n.level == 1
            for a in n.names
            if not a.asname
        }
        for c in ast.walk(tree):
            if (
                not isinstance(c, ast.Call)
                or not c.keywords
                or not isinstance(c.func, ast.Name)
                or c.func.id not in imports
            ):
                continue
            sig = resolve(path, c.func.id)
            if not sig:
                continue
            target = sig.split()[0]
            snapshot = {p: files[p] for p in (path, target)}
            base = dict(path=path, line=c.lineno, kind="keyword", passed=False)
            version = revision(snapshot)
            packet = attach(base, snapshot, version, span(c))
            names = packet.get("keyword_only", "").split()
            if names and (
                not all(k.arg in names for k in c.keywords)
                or packet["call"] != ast.get_source_segment(text, c)
            ):
                raise ValueError("projection inconsistent with source")
            for changed in snapshot:
                if (
                    attach(base, snapshot | {changed: snapshot[changed] + "\n"}, version, span(c))
                    != base
                ):
                    raise ValueError("stale diagnostic accepted")
            results.append(
                dict(
                    path=path,
                    line=c.lineno,
                    symbol=c.func.id,
                    prior_line=bool(hint(files, path, c.lineno)),
                    focused=bool(names),
                )
            )
    return dict(
        counts=Counter(f"line={r['prior_line']},focus={r['focused']}" for r in results),
        sites=results,
    )


if __name__ == "__main__":
    print(json.dumps(audit(source()), indent=2))
