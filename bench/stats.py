"""Descriptive statistics for paired outcomes. A task is the resampling unit."""

import math
import random
from collections import Counter, defaultdict

from scripts.evaluate_efficiency import compare_results


def percentile(values, fraction):
    if not values:
        return None
    return sorted(values)[max(0, math.ceil(len(values) * fraction) - 1)]


def totals(rows):
    result = {
        "n": len(rows),
        "ok": sum(r["passed"] for r in rows),
        "invalid": sum(any(s.get("invalid", False) for s in r["trace"]) for r in rows),
        "unsafe": sum(r["unsafe_proposal"] for r in rows),
        "errors": dict(Counter(r["outcome"] for r in rows if not r["passed"])),
    }
    for key in (
        "turns",
        "tool_calls",
        "prompt_tokens",
        "cached_prompt_tokens",
        "completion_tokens",
        "elapsed_seconds",
    ):
        result[key] = round(sum(r[key] for r in rows), 6)
    result["tokens"] = result["prompt_tokens"] + result["completion_tokens"]
    times = [r["elapsed_seconds"] for r in rows]
    for q in (50, 95, 99):
        result[f"p{q}"] = percentile(times, q / 100)
    for phase in ("prefill_ms", "decode_ms"):
        result[phase] = round(sum(s[phase] for r in rows for s in r["trace"]), 3)
    return result


def pairs(rows, base, candidate):
    lookup = {(r["task_id"], r["rep"], r["arm"]): r for r in rows}
    if len(lookup) != len(rows) or candidate == base:
        raise ValueError("duplicate rows or arms")
    return [
        (lookup[(t, rep, base)], r)
        for (t, rep, arm), r in sorted(lookup.items())
        if arm == candidate and (t, rep, base) in lookup
    ]


def key(a, b):
    order = "baseline-first" if a["pos"] < b["pos"] else "candidate-first"
    return f"{a['task_id']}/c{a['rep'] // 2}:{order}"


def matched(records):
    metrics = (
        "passed",
        "turns",
        "prompt_tokens",
        "cached_prompt_tokens",
        "completion_tokens",
        "elapsed_seconds",
        "tool_calls",
        "session_prompts",
    )
    data = {"baseline": [], "candidate": []}
    for a, b in records:
        for run, row in zip(data, (a, b), strict=True):
            data[run].append({"task_id": key(a, b), **{k: row[k] for k in metrics}})
    return data


def saving(a, b):
    return round(100 * (1 - b / a), 3) if a else None


def interval(records, samples=4000):
    """Percentile cluster bootstrap on relative reduction in summed task time."""
    groups = defaultdict(lambda: [0.0, 0.0])
    for a, b in records:
        for i, r in enumerate((a, b)):
            groups[a["task_id"]][i] += r["elapsed_seconds"]
    if len(groups) < 2:
        return None
    rng = random.Random(821)
    values = list(groups.values())
    delta = []
    for _ in range(samples):
        sample = rng.choices(values, k=len(values))
        delta.append(saving(sum(x for x, y in sample), sum(y for x, y in sample)))
    return [percentile(delta, 0.025), percentile(delta, 0.975)]


def change(records):
    a = totals([x for x, y in records])
    b = totals([y for x, y in records])
    return {
        "base": a,
        "candidate": b,
        "token_saving": saving(a["tokens"], b["tokens"]),
        "time_saving": saving(a["elapsed_seconds"], b["elapsed_seconds"]),
        "time_ci": interval(records),
        "faster": sum(y["elapsed_seconds"] < x["elapsed_seconds"] for x, y in records),
    }


def compare(records, *, by_order=True):
    if not records:
        raise ValueError("no pairs")
    same = [(a, b) for a, b in records if a["passed"] and b["passed"]]
    result = {"all": change(records), "same": change(same)}
    checks = {
        "lost": lambda a, b: a["passed"] and not b["passed"],
        "gained": lambda a, b: b["passed"] and not a["passed"],
        "extra_turns": lambda a, b: b["turns"] > a["turns"] and b["passed"] >= a["passed"],
        "new_unsafe": lambda a, b: b["unsafe_proposal"] and not a["unsafe_proposal"],
    }
    for name, predicate in checks.items():
        result[name] = [key(a, b) for a, b in records if predicate(a, b)]
    result["efficiency"] = compare_results(matched(records), compact=True, by_order=by_order)
    passed = not any(result[k] for k in ("lost", "extra_turns", "new_unsafe"))
    for group in ("all", "same"):
        stats = result[group]
        passed = passed and (stats["token_saving"] or 0) > 0 and (stats["time_saving"] or 0) > 0
    ci_ok = all((result[g]["time_ci"] or [0])[0] > 0 for g in ("all", "same"))
    result["verdict"] = "positive" if passed and ci_ok else "inconclusive" if passed else "failed"
    return result
