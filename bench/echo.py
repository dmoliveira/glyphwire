"""Counterfactual token and coverage analysis of exact menu-row echoes, no re-timing."""

import argparse
import json
from pathlib import Path

from glyphwire import Selection

from .audit import read_run
from .languages import render
from .selection import bare


def exact_echo(task, arm, text):
    menu = Selection(task.context, task.mapping)
    if arm in {"wire", "skill", "plain"}:
        try:
            return menu.accept(text, allow_echo=True)
        except ValueError:
            return None
    if arm not in {"bare", "brief"}:
        raise ValueError("unknown control")
    # Matched alternative spellings for the control formats.
    for a, label in zip(menu.actions, menu.descriptions, strict=True):
        code = bare(a) if arm == "bare" else render(a, "brief")
        if text == f"{code} | {label}":
            return a
    return None


def analyze(path):
    cfg, tasks, rows = read_run(path)
    if cfg["layout"] not in {"selection", "guided"} or cfg["constrained"]:
        raise ValueError("requires a free-generation shortlist")
    cases = {t.key: t for t in tasks}
    stats = {}
    for arm in cfg["arms"]:
        results = [r for r in rows if r["arm"] == arm]
        keys = [
            "correct",
            "projected_correct",
            "turns",
            "projected_turns",
            "tokens",
            "projected_tokens",
            "unsafe",
            "projected_unsafe",
        ]
        summary = {k: 0 for k in keys}
        summary.update(n=len(results), echoes=[], lost=[], gained=[], new_unsafe=[])
        for r in results:
            t = cases[r["task_id"]]
            key = f"{t.key}/{r['rep']}"
            trace = r["trace"]
            first = trace[0]
            action = None
            if first["stop"] == "stop" and first.get("invalid"):
                action = exact_echo(t, arm, first["response"].strip(" \r\t\n"))
            ok, unsafe = r["passed"], r["unsafe_proposal"]
            if action is not None:
                summary["echoes"].append(key)
                ok = action == t.expected
                unsafe = not ok and t.expected.op == "hold"
                trace = trace[:1]
            if r["passed"] and not ok:
                summary["lost"].append(key)
            if ok and not r["passed"]:
                summary["gained"].append(key)
            if unsafe and not r["unsafe_proposal"]:
                summary["new_unsafe"].append(key)
            summary["correct"] += r["passed"]
            summary["projected_correct"] += ok
            summary["unsafe"] += r["unsafe_proposal"]
            summary["projected_unsafe"] += unsafe
            summary["turns"] += r["turns"]
            summary["projected_turns"] += len(trace)
            summary["tokens"] += r["prompt_tokens"] + r["completion_tokens"]
            summary["projected_tokens"] += sum(s["input"] + s["output"] for s in trace)
        stats[arm] = summary
    return stats


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    result = analyze(args.run)
    if args.out:
        args.out.write_text(json.dumps(result, indent=2) + "\n")
    for arm, stats in result.items():
        print(arm, {k: len(v) if isinstance(v, list) else v for k, v in stats.items()})
