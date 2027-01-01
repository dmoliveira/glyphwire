"""Recompute every response, cross-check all keyword lists and score paired outcomes."""

import ast
import json
import sys
from hashlib import sha256
from pathlib import Path

from glyphwire._json import load

from ..agents.report import compare, score
from ..imports.study import Project as Plain
from ..stats import pairs, saving
from .study import ARMS, MODELS, TASKS, TOOLS, Project, digest, schedule

OUT = Path("results/focused")


def check_packet(ws, packet, base):
    hints = 0
    for f in packet:
        p = f["path"]
        snippet = f.pop("call", None)
        signature = f.pop("signature", None)
        names = f.pop("keyword_only", None)
        if signature:
            hints += 1
        if not snippet:
            if names:
                raise ValueError("keywords without call")
            continue
        parsed = ast.parse(ws.files[p])
        (c,) = [
            n
            for n in ast.walk(parsed)
            if isinstance(n, ast.Call) and n.lineno == f["line"] and n.keywords
        ]
        if ast.get_source_segment(ws.files[p], c) != snippet:
            raise ValueError("inexact snippet")
        if names:
            hints += 1
            (module,) = [
                n.module
                for n in parsed.body
                if isinstance(n, ast.ImportFrom)
                and n.level == 1
                and any(a.name == c.func.id for a in n.names)
            ]
            target = p.split("/")[0] + "/" + module + ".py"
            (fn,) = [
                n
                for n in ast.parse(ws.original[target]).body
                if isinstance(n, ast.FunctionDef) and n.name == c.func.id
            ]
            if names.split() != [a.arg for a in fn.args.kwonlyargs]:
                raise ValueError("wrong names")
    if packet != base:
        raise ValueError("test evidence changed")
    return hints


def replay(row, project=Project):
    ws = project(row["task"], row["arm"])
    plain = Plain(row["task"], "paths", tasks={row["task"]: ws.lines}, files=ws.original)
    plain.files = ws.files.copy()  # The caller may seed only a subset of keyword labels.
    schema = {t["name"]: set(t["inputSchema"]["required"]) for t in TOOLS}
    first = {}
    lookups = bad = hints = contexts = 0
    sequence = True
    if row["calls"] != len(row["actions"]) or row["calls"] > 16:
        raise ValueError("count")
    for i, a in enumerate(row["actions"]):
        name, args = a["tool"], a["args"]
        if set(args) != schema[name] or any(type(x) is not str for x in args.values()):
            raise ValueError("schema")
        reply = "Tool budget exhausted. Stop now."
        if i < 12:
            p = args.get("path")
            seen = p in ws.read
            reply = ws.call(name, args)
            baseline = plain.call(name, args)
            if name == "run_tests":
                hints += check_packet(ws, load(reply), load(baseline))
            elif baseline != reply:
                raise ValueError("tool evidence changed")
            if name == "lookup":
                lookups += 1
                bad += reply in ("No direct declaration", "Invalid path")
            if name == "context":
                contexts += 1
            if name == "rename" and reply == "Saved":
                sequence &= seen and ws.reproduced
                first.setdefault(p, ws.files[p] == ws.original[p])
        if digest(reply) != a["result"]:
            raise ValueError("digest")
    for p in ws.lines:
        if ws.files[p] == ws.original[p]:
            compile(ws.files[p], p, "exec")
    r = score(
        row,
        ws,
        first_correct=len(first) == len(ws.lines) and all(first.values()),
        dep_reads=lookups,
        invalid_reads=bad,
        contexts=contexts,
        hints=hints,
    )
    if not sequence:
        r.update(passed=False, outcome="edit before inspection")
    r.pop("sql")
    return r | dict(
        tokens=r["prompt_tokens"] + r["output"],
        cached=r["cached_prompt_tokens"],
        uncached=r["prompt_tokens"] - r["cached_prompt_tokens"],
    )


def totals(rows):
    fields = "first_correct passed turns calls dep_reads contexts hints tokens cached uncached output seconds".split()
    return {
        arm: {k: round(sum(r[k] for r in rows if r["arm"] == arm), 6) for k in fields}
        for arm in ARMS
    }


def comparison(rows, a, b):
    data = compare(rows, a, b)
    data.pop("verdict")
    data["first_losses"] = [
        x["task"] for x, y in pairs(rows, a, b) if x["first_correct"] and not y["first_correct"]
    ]
    data["gate"] = (
        data["gate"]
        and not data["first_losses"]
        and all((data[g]["uncached_input_saving"] or 0) >= 10 for g in ("all", "same"))
    )
    if (a, b) != ("auto", "keys"):
        data.pop("gate")
    return data


def analyze(raw):
    rows = []
    for line, plan in zip(raw.splitlines(), schedule(), strict=True):
        row = load(line.decode())
        if not plan.items() <= row.items() or row["seconds"] <= 0:
            raise ValueError("schedule")
        rows.append(replay(row))
    groups = {}
    for key, size in (("multi", 2), ("nested", 1), ("combined", 0)):
        group = [r for r in rows if not size or len(TASKS[r["task"]]) == size]
        values = totals(group)
        groups[key] = dict(
            totals=values,
            saved={
                k: saving(values["auto"][k], values["keys"][k])
                for k in ("tokens", "uncached", "turns", "seconds")
            },
        )
    models = {
        m: {
            f"{a}_to_{b}": comparison([r for r in rows if r["model"] == m], a, b)
            for a, b in (("auto", "keys"), ("auto", "calls"), ("calls", "keys"))
        }
        for m in MODELS
    }
    fields = "model task arm pos first_correct passed turns calls seconds dep_reads contexts hints tokens cached uncached output".split()
    return dict(
        sha256=sha256(raw).hexdigest(),
        groups=groups,
        models=models,
        trials=[
            {k: r[k] for k in fields} | dict(actions=[a["tool"] for a in r["actions"]])
            for r in rows
        ],
    )


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "trials.jsonl"
    print(json.dumps(analyze(path.read_bytes()), indent=2))
