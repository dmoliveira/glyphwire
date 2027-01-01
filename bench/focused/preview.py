"""Exploratory one-label suggestions. No execution, writes or model calls."""

import ast
import json

from ..imports.study import source
from .adapter import attach, revision
from .report import OUT
from .study import TASKS, span


def suggest(result, files, version, location):
    packet = attach(result, files, version, location)
    if packet is result:
        return
    call = ast.parse(packet["call"], mode="eval").body
    names = set(packet["keyword_only"].split())
    supplied = [kw.arg for kw in call.keywords]
    if len(set(supplied)) != len(supplied):
        return
    unknown = set(supplied) - names
    unused = names - set(supplied)
    if len(unknown) != 1 or len(unused) != 1:
        return
    return dict(old=unknown.pop(), new=unused.pop())


def change(text, kw, value):
    lines = text.encode().splitlines(keepends=True)
    line = lines[kw.lineno - 1]
    col = kw.col_offset
    if not line[col:].startswith(kw.arg.encode()):
        raise ValueError("ambiguous source spelling")
    lines[kw.lineno - 1] = line[:col] + value.encode() + line[col + len(kw.arg.encode()) :]
    return b"".join(lines).decode()


def site_call(text, row):
    return next(
        n
        for n in ast.walk(ast.parse(text))
        if isinstance(n, ast.Call)
        and n.lineno == row["line"]
        and isinstance(n.func, ast.Name)
        and n.func.id == row["symbol"]
        and n.keywords
    )


def evaluate(sites):
    rows = []
    live = {site for sites_in_task in TASKS.values() for site in sites_in_task}
    for site in sites:
        path = site["path"]
        text = source()[path]
        call = site_call(text, site)
        (module,) = [
            n.module
            for n in ast.parse(text).body
            if isinstance(n, ast.ImportFrom)
            and n.level == 1
            and any(a.name == site["symbol"] for a in n.names)
        ]
        target = path.split("/")[0] + "/" + module + ".py"
        base = dict(path=path, line=site["line"], kind="keyword", passed=False)
        for i, kw in enumerate(call.keywords):
            broken = change(text, kw, "missing_label")
            current = site_call(broken, site)
            files = {path: broken, target: source()[target]}
            proposal = suggest(base, files, revision(files), span(current))
            restored = None
            if proposal:
                restored = (
                    proposal["old"] == "missing_label"
                    and change(broken, current.keywords[i], proposal["new"]) == text
                )
            rows.append(
                dict(
                    path=path,
                    line=site["line"],
                    slot=i + 1,
                    live_site=(path, site["line"]) in live,
                    restored=restored,
                )
            )
    return dict(
        cases=len(rows),
        suggested=sum(r["restored"] is not None for r in rows),
        wrong=sum(r["restored"] is False for r in rows),
        rows=rows,
    )


if __name__ == "__main__":
    print(json.dumps(evaluate(json.loads((OUT / "coverage.json").read_text())["sites"]), indent=2))
