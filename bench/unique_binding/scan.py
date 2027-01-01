"""Measure the denominator across all sibling modules in the four pinned slices."""

import ast
import json
from collections import Counter

from ..dispatch.study import snapshot
from ..focused.adapter import attach, revision
from ..focused.preview import change, suggest
from ..focused.study import span
from .resolve import resolve


def scan():
    files = snapshot()
    counts = Counter(modules=len(files))
    sites = []
    for path, text in sorted(files.items()):
        tree = ast.parse(text)
        imports = {
            a.name: n.module
            for n in tree.body
            if isinstance(n, ast.ImportFrom) and n.level == 1 and n.module
            for a in n.names
            if not a.asname
        }
        for c in ast.walk(tree):
            if not isinstance(c, ast.Call) or not c.keywords:
                continue
            counts["keyword_calls"] += 1
            counts["named_slots"] += sum(k.arg is not None for k in c.keywords)
            if not isinstance(c.func, ast.Name) or c.func.id not in imports:
                continue
            counts["direct_import_calls"] += 1
            target = path.split("/")[0] + "/" + imports[c.func.id] + ".py"
            if target not in files:
                continue
            base = dict(
                operation="restore_labels", kind="keyword", path=path, line=c.lineno, passed=False
            )
            pair = {path: text, target: files[target]}
            if attach(base, pair, revision(pair), span(c)) is base:
                continue
            counts["eligible_calls"] += 1
            results = []
            for kw in c.keywords:
                broken = change(text, kw, "gw_missing")
                new = next(
                    n
                    for n in ast.walk(ast.parse(broken))
                    if isinstance(n, ast.Call)
                    and span(n)[:2] == span(c)[:2]
                    and isinstance(n.func, ast.Name)
                    and n.func.id == c.func.id
                )
                pair = {path: broken, target: files[target]}
                packet = dict(result=base, files=pair, version=revision(pair), location=span(new))
                hit = resolve(**packet)
                prior = suggest(**packet)
                counts["mutations"] += 1
                counts["previous"] += int(bool(prior))
                counts["restored"] += int(bool(hit))
                if prior and prior["new"] != kw.arg:
                    raise ValueError("wrong previous label")
                if hit and hit["restored"] != text:
                    raise ValueError("wrong repair")
                results.append(dict(label=kw.arg, previous=bool(prior), restored=bool(hit)))
            sites.append(dict(path=path, line=c.lineno, symbol=c.func.id, results=results))
    return dict(counts=counts, sites=sites)


if __name__ == "__main__":
    print(json.dumps(scan(), indent=2))
