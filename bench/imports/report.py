"""Verify evidence against pinned callers. Report task-level matched comparisons."""

import json
import sys
from hashlib import sha256
from pathlib import Path

from glyphwire._json import load

from ..agents.report import score
from ..contracts.report import compare_model, summary
from .study import MODELS, TOOLS, Project, digest, schedule, source

OUT = Path("results/imports")


def replay(row):
    ws = Project(row["task"], row["arm"])
    plain = Project(row["task"], "paths")
    schema = {t["name"]: set(t["inputSchema"]["required"]) for t in TOOLS}
    first = {}
    lookups = missing = offers = 0
    if row["calls"] != len(row["actions"]) or row["calls"] > 16:
        raise ValueError("action count")
    for i, a in enumerate(row["actions"]):
        name, args = a["tool"], a["args"]
        if set(args) != schema[name] or any(type(x) is not str for x in args.values()):
            raise ValueError("schema")
        reply = "Tool budget exhausted. Stop now."
        if i < 12:
            reply = ws.call(name, args)
            baseline = plain.call(name, args)
            if name == "run_tests":
                packet = load(reply)
                offers += sum(bool(item.pop("signature", None)) for item in packet)
                if packet != load(baseline):
                    raise ValueError("different test evidence")
            elif baseline != reply:
                raise ValueError("different tool evidence")
            if name == "lookup":
                lookups += 1
                missing += reply in ("No direct declaration", "Invalid path")
            if name == "rename" and reply == "Saved":
                p, correct = ws.edits[-1]
                first.setdefault(p, correct)
                if correct != (ws.files[p] == source()[p]):
                    raise ValueError("restoration mismatch")
        if digest(reply) != a["result"]:
            raise ValueError("digest mismatch")
    for path in ws.lines:
        if ws.files[path] == source()[path]:
            compile(ws.files[path], path, "exec")
    if len(ws.lines) == 1 and offers:
        raise ValueError("control hint")
    r = score(
        row,
        ws,
        first_correct=len(first) == len(ws.lines) and all(first.values()),
        first_invalid=not all(first.values()),
        dep_reads=lookups,
        invalid_reads=missing,
        extra_writes=len(ws.edits) - len(first),
        hints=offers,
    )
    r.pop("sql")
    return r


def analyze(raw):
    rows = []
    for line, plan in zip(raw.splitlines(), schedule(), strict=True):
        row = load(line.decode())
        if not plan.items() <= row.items() or row["seconds"] <= 0:
            raise ValueError("schedule")
        rows.append(replay(row))
    groups = {}
    for key, n in (("multi", 2), ("controls", 1), ("combined", 0)):
        subset = [r for r in rows if not n or len(Project(r["task"], r["arm"]).lines) == n]
        models = {}
        for model in MODELS:
            item = compare_model([r for r in subset if r["model"] == model])
            if n != 2:
                item.pop("gate")
            models[model] = item
        groups[key] = summary(subset) | dict(models=models)
    keys = "task model arm pos passed first_correct turns calls seconds dep_reads extra_writes hints".split()
    return dict(
        sha256=sha256(raw).hexdigest(),
        groups=groups,
        trials=[
            {k: r[k] for k in keys}
            | dict(
                tokens=r["prompt_tokens"] + r["output"],
                uncached=r["prompt_tokens"] - r["cached_prompt_tokens"],
                cached=r["cached_prompt_tokens"],
                actions=[a["tool"] for a in r["actions"]],
            )
            for r in rows
        ],
    )


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "trials.jsonl"
    print(json.dumps(analyze(path.read_bytes()), indent=2))
