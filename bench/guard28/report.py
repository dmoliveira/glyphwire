"""Offline replay. Address resolution never gets the task's intended names."""

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

from glyphwire._json import load

from ..shape24.report import compare, total
from .study import ARMS, MODELS, OUT, TASKS, jobs, require, rows, source

ORIGINAL = re.compile(r"        and isinstance\(([a-zA-Z_]\w*), int\)")
WIDE = re.compile(r"        and isinstance\(([a-zA-Z_]\w*), \(int, float\)\)")


def resolve(lines, start, arm, raw, infer=False):
    try:
        edits = load(raw)
    except ValueError:
        return "json", None
    if type(edits) is not list or not 0 < len(edits) <= len(lines):
        return "shape", None
    old = {i: m[1] for i, line in enumerate(lines, start) if (m := ORIGINAL.fullmatch(line))}
    changes = {}
    for e in edits:
        if type(e) is not list or len(e) != (3 if arm == "pair" else 2):
            return "shape", None
        if arm == "name":
            hits = [i for i, v in old.items() if v == e[0]]
            if len(hits) != 1:
                return "ambiguous" if hits else "missing", None
            n = hits[0]
        else:
            n = e[0]
            if type(n) is not int or n not in old:
                return "missing", None
        if n in changes:
            return "duplicate", None
        if arm == "pair" and old[n] != e[1]:
            return "mismatch", None
        if type(e[-1]) is not str or not (new := WIDE.fullmatch(e[-1])):
            return "replacement", None
        if (infer or arm != "line") and new[1] != old[n]:
            return "subject", None
        changes[n] = e[-1]
    return "applied", [changes.get(n, line) for n, line in enumerate(lines, start)]


def score(r, shift=False, infer=False):
    k = r["task"]
    status, result = resolve(source(k, shift), TASKS[k]["start"], r["arm"], r["reply"], infer)
    if result is not None:
        status = "correct" if result == source(k, shift, True) else "wrong"
    return r | dict(status=status, passed=status == "correct")


def records(root=OUT):
    for m in range(2):
        for (meta, _, _), r in zip(jobs(m), rows(root, m), strict=True):
            require(meta.items() <= r.items(), "binding")
            require(
                r["calls"] == 0
                and len(r["steps"]) == 1
                and type(r["output"]) is int
                and r["output"] > 0
                and math.isfinite(r["seconds"])
                and r["seconds"] > 0,
                "usage",
            )
            a, b = r["steps"][0]
            require(type(a) is type(b) is int and a > 0 and 0 <= b <= a, "input")
            yield r


def breakdown(group):
    d = total(group)
    del d["reserved_only"]
    d["uncached"] = d["tokens"] - d["cached_prompt_tokens"]
    d["blocked"] = len(group) - d["passed"] - d["status"].get("wrong", 0)
    return d


def analyze(root=OUT):
    raw = list(records(root))
    current = {arm: [score(r) for r in raw if r["arm"] == arm] for arm in ARMS}
    result = {}
    for arm, group in current.items():
        shifted = [score(r, True) for r in group]
        result[arm] = dict(
            current=breakdown(group),
            shifted=breakdown(shifted),
            models={m: breakdown([r for r in group if r["model"] == m]) for m in MODELS},
            sizes={
                str(n): breakdown([r for r in group if len(TASKS[r["task"]]["names"]) == n])
                for n in (6, 12, 24)
            },
            matched=compare(current["line"], group),
        )
    result["inferred"] = {}
    for shift in (False, True):
        group = current["line"]
        pairs = [(score(r, shift), score(r, shift, True)) for r in group]
        result["inferred"]["shifted" if shift else "current"] = dict(
            statuses=dict(Counter(b["status"] for a, b in pairs)),
            false_blocks=sum(a["passed"] and not b["passed"] for a, b in pairs),
            caught=sum(a["status"] == "wrong" and b["status"] == "subject" for a, b in pairs),
        )
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1])
    data = analyze(root)
    path = root / "summary.json"
    if "--check" in sys.argv:
        require(json.loads(path.read_text()) == data, "summary")
    else:
        path.write_text(json.dumps(data, indent=2) + "\n")
    for arm in ARMS:
        a = data[arm]
        print(arm, a["current"], a["shifted"]["status"], a["matched"]["saved"])
    print(data["inferred"])
