"""Replay model observations, re-run local binding and compare on matched workload."""

import json
import math
import sys
from hashlib import sha256
from pathlib import Path

from glyphwire._json import load

from ..dispatch.report import compare, identity
from ..focused.report import replay
from ..stats import interval, saving
from .study import MODELS, decision, digest, project, schedule

OUT = Path("results/unique-binding")
FIELDS = "first_correct passed turns calls tokens uncached cached output elapsed".split()
COSTS = ("turns", "tokens", "uncached", "elapsed")


def verify(row):
    ws = project(row["task"], row["arm"])
    expected = decision(ws) if row["policy"] == "gate" else None
    if (
        row["local"] != expected
        or not math.isfinite(row["elapsed"])
        or not 0 < row["elapsed"]
        or not 0 <= row["seconds"] <= row["elapsed"]
    ):
        raise ValueError("bad decision or timing")
    if expected is not None:
        if any(row[k] for k in ("steps", "output", "actions", "calls", "seconds")):
            raise ValueError("local row has agent activity")
        correct = expected["result"] == digest(ws.original[ws.target])
        checked = row | dict(
            passed=correct, first_correct=correct, turns=0, tokens=0, cached=0, uncached=0, rep=0
        )
    else:
        if row["seconds"] <= 0 or not row["steps"]:
            raise ValueError("missing live measurements")
        checked = replay(row, project)
    return checked | dict(
        task_id=row["task"].split("-")[0], elapsed_seconds=row["elapsed"], arm=row["policy"]
    )


def total(rows):
    return dict(
        n=len(rows),
        sessions=sum(r["local"] is None for r in rows),
        **{k: round(sum(r[k] for r in rows), 6) for k in FIELDS},
    )


def group(pairs):
    a, b = (total(side) for side in zip(*pairs, strict=True))
    return dict(
        agent=a,
        gate=b,
        savings={k: saving(a[k], b[k]) for k in COSTS},
        time_ci=interval(pairs),
        extra_requests=[
            identity(y) for x, y in pairs if y["turns"] > x["turns"] and y["passed"] >= x["passed"]
        ],
        losses=[
            identity(y)
            for x, y in pairs
            if any(x[k] and not y[k] for k in ("first_correct", "passed"))
        ],
        faster=sum(y["elapsed"] < x["elapsed"] for x, y in pairs),
    )


def mix(groups, fraction):
    def mean(arm, k):
        return sum(
            w * groups[g][arm][k] / groups[g][arm]["n"]
            for g, w in (("local", fraction), ("fallback", 1 - fraction))
        )

    return {k: saving(mean("agent", k), mean("gate", k)) for k in COSTS}


def analyze(raw):
    rows = []
    for plan, line in zip(schedule(), raw.splitlines(), strict=True):
        row = load(line.decode())
        if not plan.items() <= row.items():
            raise ValueError("schedule")
        rows.append(verify(row))
    pairs = []
    for i in range(0, len(rows), 2):
        a, b = sorted(rows[i : i + 2], key=lambda r: r["policy"])
        if identity(a) != identity(b):
            raise ValueError("mismatch")
        pairs.append((a, b))
    local = [p for p in pairs if p[1]["local"] is not None]
    fallback = [p for p in pairs if p[1]["local"] is None]
    groups = {
        k: group(v) for k, v in (("combined", pairs), ("local", local), ("fallback", fallback))
    }
    models = {m: group([p for p in pairs if p[0]["model"] == m]) for m in MODELS}
    # The matched evaluator requires positive turns. Zero-turn local jobs stay in all headline metrics.
    agent_pairs = compare([r for pair in fallback for r in pair], "agent", "gate")
    all_pairs = groups["combined"]
    gate = (
        not all_pairs["extra_requests"]
        and not all_pairs["losses"]
        and all(y["passed"] for _, y in local)
        and all(g["savings"][k] > 0 for g in models.values() for k in ("tokens", "uncached"))
        and all_pairs["time_ci"][0] > 0
        and groups["fallback"]["savings"]["elapsed"] >= -5
    )
    return dict(
        sha256=sha256(raw).hexdigest(),
        criteria_met=gate,
        groups=groups,
        models=models,
        fallback_comparison=agent_pairs,
        projected={str(i): mix(groups, i / 100) for i in (0, 5, 10, 25, 50, 75, 100)},
        trials=[
            {k: r[k] for k in ["task", "model", "policy", "pos", "local", *FIELDS]}
            | dict(actions=[a["tool"] for a in r["actions"]])
            for r in rows
        ],
    )


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "trials.jsonl"
    print(json.dumps(analyze(path.read_bytes()), indent=2))
