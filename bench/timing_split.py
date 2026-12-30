"""Descriptive checks for order effects on the full, already scored populations."""

import json
from collections import Counter, defaultdict
from statistics import median

from .stats import pairs, saving

SPLITS = ("all", "baseline_first", "candidate_first", "sweep_1", "sweep_2")


def _numbers(matched):
    totals, changes = Counter(), []
    for a, b in matched:
        changes.append(a["elapsed_ns"] - b["elapsed_ns"])
        for name, row in (("baseline", a), ("candidate", b)):
            totals[name + "_ns"] += row["elapsed_ns"]
            totals[name + "_tokens"] += sum(x["input"] + x["output"] for x in row["trace"])
        totals["lost"] += a["ok"] and not b["ok"]
        totals["gained"] += b["ok"] and not a["ok"]
        totals["extra_turns"] += len(b["trace"]) > len(a["trace"])
    return dict(
        pairs=len(matched),
        time_saved_pct=saving(totals["baseline_ns"], totals["candidate_ns"]),
        median_ms_saved=round(median(changes) / 1e6, 6),
        faster=sum(x > 0 for x in changes),
        slower=sum(x < 0 for x in changes),
        **totals,
    )


def split(records, baseline, candidate):
    """Require both orders per request. Never discard a slow observation."""
    by_task = Counter()
    groups = defaultdict(list)
    matches = pairs(records, baseline, candidate)
    if not matches or len(records) != 2 * len(matches):
        raise ValueError("expected paired arms only")
    for a, b in matches:
        if a["pos"] == b["pos"] or a["rep"] not in (0, 1):
            raise ValueError("ambiguous order")
        by_task[a["task_id"], a["pos"] < b["pos"]] += 1
        for key in (
            "all",
            "baseline_first" if a["pos"] < b["pos"] else "candidate_first",
            f"sweep_{a['rep'] + 1}",
        ):
            groups[key].append((a, b))
    if len(by_task) != len(matches) or len({a["task_id"] for a, b in matches}) * 2 != len(matches):
        raise ValueError("not all tasks have opposite orders")
    return {k: _numbers(groups[k]) for k in SPLITS}


def check(path, model, study, base, candidate, time, lost, gained, extra, faster, slower):
    group = "regression" if study == "regression" else "new"
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    sample = [
        r
        for r in rows
        if r.get("group", group) == group and r.get("kind") not in ("ambiguous", "unavailable")
    ]
    expected = {(r["task_id"], r["rep"]): r["reply"] for r in sample if r["arm"] == "direct"}
    if any(x["status"] == "defer" for x in expected.values()):
        raise ValueError("direct reply did not answer eligible question")
    records = [
        r | {"ok": r["reply"] == expected[r["task_id"], r["rep"]]}
        for r in sample
        if r["arm"] in (base, candidate)
    ]
    parts = split(records, base, candidate)
    sums = parts["all"]
    size = {"regression": 800, "control": 1102, "transfer": 1050}.get(study, 1200)
    if sums["pairs"] != len(expected) or sums["pairs"] != size:
        raise ValueError("unexpected attempt count")
    if (time, lost, gained, extra, faster, slower) != (
        sums["time_saved_pct"],
        sums["lost"],
        sums["gained"],
        sums["extra_turns"],
        sums["faster"],
        sums["slower"],
    ):
        raise ValueError(f"disagrees with primary outcomes {model} {study} {base}")
    return [
        dict(model=model, study=study, baseline=base, candidate=candidate, subset=k, **v)
        for k, v in parts.items()
    ]
