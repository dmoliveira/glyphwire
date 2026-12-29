"""Audit transport bytes, prompts, constrained answers, timing and paired comparisons."""

import argparse
import json
import math
from collections import Counter

from examples.verified_reply import check_copy
from glyphwire import lookup
from glyphwire._json import load

from . import stats
from .audit import Replay, comparable
from .host import arguments
from .live import signature
from .read_audit import describe, observe
from .read_paired_run import OUT, Decision, packet, render
from .read_pairs import ARMS, SIZES, SYSTEM, TASKS, sequence, tasks
from .read_report import no_bounds
from .read_run import MODEL_HASHES, read_records, sha


class Recorded(Replay):
    def __init__(self, row, text):
        super().__init__(row["trace"])
        self.text = text

    def read_fixture(self, t, arm, layout):
        return self.text


def replay(t, arm, row, text):
    if row["content_bytes"] != len(text.encode()) or row["content_sha256"] != sha(text.encode()):
        raise ValueError("changed payload")
    # Model clocks are rounded to microseconds. Direct reads retain the full
    # nanosecond measurement. Never use a rounding allowance to admit zero.
    seconds, tool_ns = row["elapsed_seconds"], row["tool_ns"]
    if (
        type(row["tool_calls"]) is not int
        or row["tool_calls"] != 1
        or type(seconds) not in (int, float)
        or not math.isfinite(seconds)
        or seconds <= 0
        or type(tool_ns) is not int
        or tool_ns <= 0
    ):
        raise ValueError("invalid transport clock")
    measured_ns = round(seconds * 1e9)
    allowance_ns = 500 if arm in ARMS[:2] else 0
    if tool_ns > measured_ns + allowance_ns:
        raise ValueError("inconsistent transport timing")
    if arm in ARMS[2:]:
        value = (
            lookup(load(text), arguments(t, "lookclient")["where"]) or "STOP"
            if arm == "local_lookup"
            else render(text)
        )
        if (
            row["turns"] != 0
            or row["value"] != value
            or row["passed"] != (value == (t.expected.ref or "STOP"))
        ):
            raise ValueError("invalid direct rendering")
        return value
    fresh = Decision(t, arm, Recorded(row, text), None, layout="lookclient").run()
    if comparable(fresh) != comparable({k: row[k] for k in fresh}):
        raise ValueError("model trace mismatch")
    for turn in row["trace"]:
        metrics = (turn[k] for k in ("wall_ms", "input", "output", "prefill_ms", "decode_ms"))
        if not all(math.isfinite(x) and x >= 0 for x in metrics) or turn["cached"]:
            raise ValueError("invalid server usage")
    # Each per-call wall time is also rounded to the nearest microsecond.
    turns_ns = sum(round(t["wall_ms"] * 1e6) for t in row["trace"])
    if tool_ns + turns_ns > measured_ns + allowance_ns + 500 * len(row["trace"]):
        raise ValueError("inconsistent request timing")
    final = row["trace"][-1]
    return None if final.get("invalid") else final["response"].strip(" \t\n\r")


def answer(x):
    if x is None:
        return None
    if x == "STOP":
        return {"status": "missing"}
    return {"status": "answer", "value": x}


def latency(rows, key):
    values = [row[key] for row in rows]
    return {
        "n": len(values),
        "total": round(sum(values), 6),
        **{f"p{p}": stats.percentile(values, p / 100) for p in (50, 95, 99)},
    }


def summarize(group, rows, methods):
    if len(rows) != SIZES[group] * 8:
        raise ValueError("incomplete comparison")
    contrasts = stats.compare(stats.pairs(rows, "original", "verified"))
    direct = stats.pairs(rows, "local_lookup", "local_verified")
    a = sum(x["elapsed_seconds"] for x, y in direct)
    b = sum(y["elapsed_seconds"] for x, y in direct)
    timing = {
        arm: {
            "seconds": latency([r for r in rows if r["arm"] == arm], "elapsed_seconds"),
            "transport_ns": latency([r for r in rows if r["arm"] == arm], "tool_ns"),
            "payload_bytes": sum(r["content_bytes"] for r in rows if r["arm"] == arm),
        }
        for arm in ARMS
    }
    grades = []
    for rep, counts in enumerate(methods):
        grades.append(
            {
                k: describe(v) if not rep and group == "fresh" else no_bounds(describe(v))
                for k, v in counts.items()
            }
        )
    return {
        "first": grades[0],
        "reverse": grades[1],
        "latency": timing,
        "model": contrasts,
        "direct": {
            "time_saving": stats.saving(a, b),
            "time_ci": stats.interval(direct),
            "faster": sum(y["elapsed_seconds"] < x["elapsed_seconds"] for x, y in direct),
        },
    }


def analyze():
    env = json.loads((OUT / "environment.json").read_text())
    if (
        env["system"] != SYSTEM
        or env["model_sha256"] != MODEL_HASHES["coder"]
        or env["cases"] != {g: signature(tasks(g)) for g in TASKS}
        or env["model_parameters"]
        != {"temperature": 0, "seed": 72, "max_tokens": 96, "cache": False}
    ):
        raise ValueError("changed protocol")
    raw = OUT / "observations.jsonl"
    data = read_records(raw)
    sessions = read_records(OUT / "sessions.jsonl")
    stops = OUT / "stops.jsonl"
    result = dict(
        sha256=sha(raw.read_bytes()),
        sessions=sessions,
        stops=read_records(stops) if stops.exists() else [],
    )
    methods = {
        group: [{k: Counter() for k in (*ARMS, "agreement")} for _ in (0, 1)] for group in TASKS
    }
    for (group, t, arm, rep, pos), row in zip(sequence(), data, strict=True):
        if (group, t.key, arm, rep, pos) != (
            row["group"],
            row["task_id"],
            row["arm"],
            row["rep"],
            row["pos"],
        ):
            raise ValueError("changed schedule")
        text = packet(t, arm)
        value = replay(t, arm, row, text)
        truth = answer(t.expected.ref or "STOP")
        if row["passed"] != (answer(value) == truth):
            raise ValueError("inconsistent grading")
        counts = methods[group][rep]
        observe(counts[arm], truth, answer(value))
        if arm == "verified":
            agree = value if value == render(text) else None
            # A separately reusable guard must agree with the frozen replay rule.
            guarded = check_copy(load(text), value)
            actual = None if guarded["status"] == "defer" else guarded
            if actual != answer(agree):
                raise ValueError("model reply guard disagrees with replay")
            observe(counts["agreement"], truth, actual)
    for g in TASKS:
        result[g] = summarize(g, [r for r in data if r["group"] == g], methods[g])
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    data = analyze()
    path = OUT / "report.json"
    if args.write:
        path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    if data != json.loads(path.read_text()):
        raise ValueError("paired read scores changed")
    for g in TASKS:
        d = data[g]
        print(g, {k: (v["correct"], v["wrong"], v["deferred"]) for k, v in d["first"].items()})
        m = d["model"]
        print(m["verdict"], {k: len(m[k]) for k in ("lost", "gained", "extra_turns", "new_unsafe")})
        for name in ("all", "same"):
            print(name, m[name]["token_saving"], m[name]["time_saving"], m[name]["time_ci"])
        print("direct", d["direct"])


if __name__ == "__main__":
    main()
