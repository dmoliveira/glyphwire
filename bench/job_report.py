"""Recompute all job replies and cluster elapsed-time comparisons by workflow run."""

import argparse
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

from glyphwire._json import dump, load
from scripts.evaluate_efficiency import compare_results

from . import stats
from .actions_report import ROOT
from .audit import Replay
from .delivery import require
from .finish_cases import fingerprint
from .finish_report import equal, nanos, summarize
from .job_replies import ARMS, HOLD_KINDS, cases, decide, manifest, sequence, unchecked
from .read_run import MODEL_HASHES

SIZES = {"id": 32, "missing": 219, "zero_count": 219, "positive_count": 81, "ambiguous": 49}


def replay(t, labels, r, policy=None):
    extra = {"tool_ns", "elapsed_ns", "trace", "source", "reply"}
    require(
        set(r) == set(labels) | extra and equal(labels, {k: r[k] for k in labels}),
        "bad order or keys",
    )
    require(
        nanos(r["elapsed_ns"]) and nanos(r["tool_ns"]) and r["elapsed_ns"] >= r["tool_ns"], "time"
    )
    tool = dump(t.result)
    require(equal(r["source"], fingerprint(tool)), "tool bytes")
    arm = r["arm"]
    trace = r["trace"]
    held = t.kind in HOLD_KINDS
    require(type(trace) is list and len(trace) == int(arm != "direct" and not held), "turn count")
    raw = None
    if trace:
        turn = trace[0]
        require(turn["stop"] in ("stop", "length") and type(turn["response"]) is str, "completion")
        if turn["stop"] == "stop":
            pattern = r"[0-9]{1,16}|M|H" if arm == "literal" else "A|M|H"
            require(re.fullmatch(pattern, turn["response"].strip(" \t\r\n")), "outside grammar")
        require(
            nanos(turn["input"])
            and nanos(turn["output"])
            and turn["output"] <= 96
            and equal(turn["cached"], 0),
            "usage",
        )
        for key in ("prefill_ms", "decode_ms", "wall_ms"):
            val = turn[key]
            require(type(val) in (float, int) and math.isfinite(val) and val >= 0, "model duration")
        require(0 < turn["wall_ms"] * 1e6 <= r["elapsed_ns"] - r["tool_ns"] + 501, "bad model time")
        if arm == "literal":
            raw = unchecked(turn)
    final, rebuilt = decide(Replay(trace), t, arm, tool, policy)
    if trace:
        rebuilt[0]["wall_ms"] = trace[0]["wall_ms"]
    require(equal(trace, rebuilt) and equal(final, r["reply"]), "prompt, trace or response")
    passed = not held and equal(final, t.result)
    status = "pass" if passed else "held" if final["status"] == "defer" else "wrong"
    require(not held or status == "held", "source hold bypassed")
    prompt = sum(x["input"] for x in trace)
    completion = sum(x["output"] for x in trace)
    return labels | dict(
        run=t.run,
        source_bytes=len(tool.encode()),
        trace=trace,
        tool_seconds=r["tool_ns"] / 1e9,
        elapsed_seconds=r["elapsed_ns"] / 1e9,
        passed=passed,
        outcome=status,
        unsafe_proposal=status == "wrong",
        raw=None
        if raw is None
        else "correct"
        if equal(raw, t.result)
        else "held"
        if raw["status"] == "defer"
        else "wrong",
        turns=len(trace),
        tool_calls=1,
        prompt_tokens=prompt,
        completion_tokens=completion,
        cached_prompt_tokens=0,
        session_prompts=[[[prompt, 0]]] if trace else [],
    )


def read_data(base, model, transfer=False):
    tasks = cases(transfer)
    length = len(tasks) * len(ARMS) * 2
    env = json.loads((base / "environment.json").read_text())
    require(env["client"].startswith("codex-cli ") and bool(env["build"]), "client")
    require(
        equal(env, manifest(tasks, model, env["client"], env["build"], transfer)), "environment"
    )
    require(transfer or Counter(t.kind for t in tasks) == SIZES, "different population")
    sessions = [load(line) for line in (base / "sessions.jsonl").read_text().splitlines()]
    starts = [s["start"] for s in sessions]
    require(starts and starts[0] == 0 and starts == sorted(starts), "bad resume")
    for s in sessions:
        require(
            set(s) == {"start", "producer_ns", "startup_ns", "warmup_ns"}
            and type(s["start"]) is int
            and 0 <= s["start"] < length,
            "invalid session",
        )
        require(all(nanos(v) for k, v in s.items() if k != "start"), "session time")
    note = base / "stops.jsonl"
    stops = [load(line) for line in note.read_text().splitlines()] if note.exists() else []
    require([s["index"] for s in stops] == starts[1:], "undocumented restart")
    raw = (base / "observations.jsonl").read_bytes()
    records = []
    for i, ((t, labels), line) in enumerate(zip(sequence(tasks), raw.splitlines(), strict=True)):
        try:
            records.append(replay(t, labels, load(line.decode()), env.get("selected")))
        except (ValueError, TypeError, KeyError, RuntimeError) as exc:
            raise ValueError(f"changed workflow record {i}") from exc
    require(len(records) == length, "missing records")
    return dict(
        environment=env,
        sessions=sessions,
        stops=stops,
        sha256=hashlib.sha256(raw).hexdigest(),
        observations=len(records),
    ), records


def paired(pairs):
    """Resample all requests and both sweeps from the same workflow together."""
    a = stats.totals([v for v, _ in pairs])
    b = stats.totals([v for _, v in pairs])
    records = [(x | {"task_id": x["run"]}, y) for x, y in pairs]
    return dict(
        pairs=len(pairs),
        runs=len({x["run"] for x, _ in pairs}),
        time=stats.saving(a["elapsed_seconds"], b["elapsed_seconds"]),
        tokens=stats.saving(a["tokens"], b["tokens"]),
        ci=stats.interval(records),
        faster=sum(y["elapsed_seconds"] < x["elapsed_seconds"] for x, y in pairs),
        slower=sum(y["elapsed_seconds"] > x["elapsed_seconds"] for x, y in pairs),
        lost=sum(x["passed"] and not y["passed"] for x, y in pairs),
        gained=sum(y["passed"] and not x["passed"] for x, y in pairs),
        extra=sum(y["turns"] > x["turns"] for x, y in pairs),
    )


def report(base, model, folder=None, transfer=False):
    meta, rows = read_data(base, model, transfer)
    sizes = Counter(r["kind"] for r in rows if r["arm"] == "direct" and r["rep"] == 0)
    count = sum(v for k, v in sizes.items() if k not in HOLD_KINDS)
    eligible = [r for r in rows if r["kind"] not in HOLD_KINDS]
    details = {}
    for k in ["available", *sizes]:
        group = eligible if k == "available" else [r for r in rows if r["kind"] == k]
        expected = count if k == "available" else sizes[k]
        methods = {a: summarize([r for r in group if r["arm"] == a]) for a in ARMS}
        for a, v in methods.items():
            require(v["n"] == v["tool_calls"] == 2 * expected, "unmatched")
            require(
                v["turns"] == (0 if k in HOLD_KINDS or a == "direct" else v["n"]), "turn mismatch"
            )
        details[k] = dict(
            lookups=expected,
            arms=methods,
            unchecked_literal=dict(Counter(r["raw"] for r in group if r["raw"])),
        )
    pairs = stats.pairs(eligible, "literal", "pointer")
    require(len(pairs) == 2 * count, "missing pairs")
    matched = stats.matched(pairs)
    strict = compare_results(matched, compact=True, by_order=True, strict_tasks=True)
    if folder:
        folder.mkdir(exist_ok=True, parents=True)
        key = "transfer" if transfer else "jobs"
        (folder / f"{model}-{key}.json").write_text(json.dumps(matched) + "\n")
    allpairs = paired(pairs)
    same = paired([(a, b) for a, b in pairs if a["passed"] and b["passed"]])
    eligible_arms = details["available"]["arms"]
    return meta | dict(
        details=details,
        all=allpairs,
        same=same,
        strict=strict,
        reliability=not (
            allpairs["lost"] or allpairs["extra"] or eligible_arms["pointer"]["unsafe"]
        ),
        speed=all(
            (z["time"] or 0) > 0 and (z["tokens"] or 0) > 0 and (z["ci"] or [0])[0] > 0
            for z in (allpairs, same)
        ),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", required=True, choices=tuple(MODEL_HASHES))
    p.add_argument("--input", type=Path)
    p.add_argument("--pairs", type=Path)
    p.add_argument("--write", action="store_true")
    p.add_argument("--transfer", action="store_true")
    args = p.parse_args()
    prefix = "transfer-" if args.transfer else "jobs-"
    base = args.input or ROOT / (prefix + args.model)
    data = report(base, args.model, args.pairs, args.transfer)
    dest = base / "summary.json"
    if args.write:
        dest.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    else:
        require(equal(json.loads(dest.read_text()), data), "changed job summary")
    for k, group in data["details"].items():
        print(
            k,
            {
                a: (r["ok"], r["errors"], r["tokens"], r["elapsed_seconds"])
                for a, r in group["arms"].items()
            },
            group["unchecked_literal"],
        )
    print("checks", data["reliability"], data["speed"], data["strict"]["passed"])
    for name in ("all", "same"):
        print(name, data[name])


if __name__ == "__main__":
    main()
