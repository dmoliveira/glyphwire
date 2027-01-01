"""Replay every tool interaction and compare all four paths."""

import json
import sys
from pathlib import Path

from glyphwire._json import load

from ..dispatch.report import compare
from ..stats import saving
from .study import MODELS, Job, digest, schedule

OUT = Path("results/mixed")
ARMS = ("agent", "upfront", "names", "hybrid")


def replay(r):
    ws = Job(r["task"], r["arm"])
    for a in r["actions"]:
        if a["name"] == "inspect_failures" and r["arm"] == "agent" and not a["args"]:
            value = ws.report()
        elif a["name"] == "repair" and set(a["args"]) == {"labels"}:
            value = ws.apply(a["args"]["labels"])
        else:
            raise ValueError("tool")
        if digest(value) != a["result"]:
            raise ValueError("reply")
    if not ws.finish().items() <= r.items() or r["calls"] != len(r["actions"]):
        raise ValueError("replay")
    if not (0 < r["prep"] < r["elapsed"] and 0 < r["seconds"] <= r["elapsed"]):
        raise ValueError("timing")
    prompt = sum(x for x, _ in r["steps"])
    cached = sum(x for _, x in r["steps"])
    return r | dict(
        task_id=r["task"],
        rep=0,
        first_correct=bool(r["attempts"] and r["attempts"][0]),
        turns=len(r["steps"]),
        tool_calls=r["calls"],
        dep_reads=0,
        contexts=0,
        seconds=r["elapsed"],
        elapsed_seconds=r["elapsed"],
        prompt_tokens=prompt,
        cached_prompt_tokens=cached,
        completion_tokens=r["output"],
        session_prompts=[r["steps"]],
        cached=cached,
        uncached=prompt - cached,
        tokens=prompt + r["output"],
        retries=max(0, len(r["attempts"]) - 1),
    )


def totals(rows):
    fields = "passed first_correct turns calls local hits misses retries tokens output uncached elapsed prep".split()
    return {k: round(sum(r[k] for r in rows), 6) for k in fields}


def analyze(folder):
    rows = []
    for controls, name in enumerate(("trials", "controls")):
        for line, plan in zip(
            (folder / f"{name}.jsonl").read_text().splitlines(), schedule(controls), strict=True
        ):
            r = load(line)
            if not plan.items() <= r.items():
                raise ValueError("plan")
            rows.append(replay(r))

    def table(model=None):
        return {
            a: totals([r for r in rows if r["arm"] == a and (not model or r["model"] == model)])
            for a in ARMS
        }

    models = {m: table(m) for m in MODELS}
    comparisons = {
        a + "-" + b: compare(rows, a, b)
        for a, b in [
            ("agent", "hybrid"),
            ("agent", "upfront"),
            ("upfront", "names"),
            ("names", "hybrid"),
            ("agent", "names"),
        ]
    }
    main = comparisons["agent-hybrid"]
    ok = (
        not main["losses"]
        and not main["extra_requests"]
        and all(
            saving(t["agent"][k], t["hybrid"][k]) > 0
            for t in models.values()
            for k in ("tokens", "elapsed")
        )
    )
    return dict(criteria_met=ok, totals=table(), models=models, comparisons=comparisons)


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT), indent=2))
