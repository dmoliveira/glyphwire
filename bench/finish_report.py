"""Rebuild the status experiment offline. Never use a recorded pass bit."""

import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from examples.verified_reply import check_copy
from glyphwire._json import load
from scripts.evaluate_efficiency import compare_results

from . import finish_cases, stats
from .audit import Replay
from .finish_cases import ARMS, decide, fingerprint, truth
from .read_paired_run import packet
from .read_run import MODEL_HASHES

ROOT = Path("results/accuracy")


def equal(x, y):
    """Use canonical JSON for comparisons so True never matches 1."""
    return json.dumps(x, sort_keys=True, allow_nan=False) == json.dumps(
        y, sort_keys=True, allow_nan=False
    )


def nanos(n):
    return type(n) is int and n > 0


def replay(t, expected, rec, text):
    extra = {"tool_ns", "elapsed_ns", "source", "reply", "trace"}
    if set(rec) != set(expected) | extra or not equal(expected, {k: rec[k] for k in expected}):
        raise ValueError("wrong experiment order or fields")
    if not equal(rec["source"], fingerprint(text)) or not equal(load(text), truth(t)):
        raise ValueError("source or reference changed")
    arm = rec["arm"]
    trace = rec["trace"]
    if type(trace) is not list or len(trace) != int(arm != "direct"):
        raise ValueError("wrong number of turns")
    if not all(nanos(rec[key]) for key in ("tool_ns", "elapsed_ns")):
        raise ValueError("invalid duration")
    for turn in trace:
        legal = ("A", "M", "H") if arm in ("reference", "echo") else (*t.ids, "STOP")
        if type(turn["response"]) is not str or turn["stop"] not in ("stop", "length"):
            raise ValueError("invalid completion")
        if turn["stop"] == "stop" and turn["response"] not in legal:
            raise ValueError("outside grammar")
        for k in ("wall_ms", "prefill_ms", "decode_ms"):
            if type(turn[k]) not in (int, float) or not math.isfinite(turn[k]) or turn[k] < 0:
                raise ValueError("invalid model duration")
        if (
            turn["wall_ms"] <= 0
            or turn["wall_ms"] * 1_000_000 > rec["elapsed_ns"] - rec["tool_ns"] + 500
        ):
            raise ValueError("impossible duration")
        if (
            not nanos(turn["input"])
            or not nanos(turn["output"])
            or turn["output"] > 96
            or not equal(turn["cached"], 0)
        ):
            raise ValueError("invalid token usage")
    if rec["tool_ns"] > rec["elapsed_ns"]:
        raise ValueError("impossible tool duration")
    reply, regenerated = decide(Replay(trace), t, arm, text)
    for turn, copy in zip(trace, regenerated, strict=True):
        copy["wall_ms"] = turn["wall_ms"]
    if not equal(regenerated, trace) or not equal(reply, rec["reply"]):
        raise ValueError("changed prompt, constraint or decoded result")

    def score(policy, answer):
        passed = equal(answer, truth(t))
        outcome = "pass" if passed else "held" if answer["status"] == "defer" else "wrong"
        return expected | dict(
            arm=policy,
            trace=trace,
            passed=passed,
            outcome=outcome,
            unsafe_proposal=outcome == "wrong",
            elapsed_seconds=rec["elapsed_ns"] / 1e9,
            tool_seconds=rec["tool_ns"] / 1e9,
            turns=len(trace),
            tool_calls=1,
            prompt_tokens=sum(x["input"] for x in trace),
            cached_prompt_tokens=0,
            completion_tokens=sum(x["output"] for x in trace),
            session_prompts=[[[x["input"], 0]] for x in trace],
            source_bytes=rec["source"]["bytes"],
            kind=truth(t)["status"],
        )

    rows = [score(arm, reply)]
    if arm == "copy":
        candidate = trace[0]["response"] if trace[0]["stop"] == "stop" else None
        rows.append(score("checked", check_copy(load(text), candidate)))
    return rows


def read_data(path, model, design=finish_cases):
    groups = design.cohorts()
    env = load((path / "environment.json").read_text())
    meta = design.manifest(groups) | dict(
        client=env["client"], model=model, model_sha256=MODEL_HASHES[model], build=env["build"]
    )
    if not equal(meta, env) or not env["client"].startswith("codex-cli ") or not env["build"]:
        raise ValueError("incompatible environment")
    sessions = [load(s) for s in (path / "sessions.jsonl").read_text().splitlines()]
    stops = path / "stops.jsonl"
    events = [load(s) for s in stops.read_text().splitlines()] if stops.exists() else []
    if not sessions or sessions[0]["start"] != 0:
        raise ValueError("missing session start")
    for entry in sessions:
        if set(entry) != {"start", "producer_ns", "startup_ns", "warmup_ns"} or not all(
            nanos(entry[k]) for k in entry if k != "start"
        ):
            raise ValueError("invalid startup data")
    texts = {t.key: packet(t, "verified") for batch in groups.values() for t in batch}
    rows = []
    h = hashlib.sha256()
    with (path / "observations.jsonl").open("rb") as fp:
        for i, ((t, expected), line) in enumerate(zip(design.sequence(groups), fp, strict=True)):
            h.update(line)
            try:
                rows.extend(replay(t, expected, load(line.decode()), texts[t.key]))
            except (KeyError, TypeError, RuntimeError, ValueError) as exc:
                raise ValueError(f"failed at observation {i}") from exc
    starts = [r["start"] for r in sessions]
    if any(type(v) is not int or not 0 <= v <= i + 1 for v in starts) or sorted(starts) != starts:
        raise ValueError("invalid restart positions")
    if [e["index"] for e in events] != starts[1:]:
        raise ValueError("restart and interruption log disagree")
    return dict(
        environment=env, sessions=sessions, stops=events, observations=i + 1, sha256=h.hexdigest()
    ), rows


def summarize(rows):
    result = stats.totals(rows)
    result["tool_seconds"] = round(sum(x["tool_seconds"] for x in rows), 6)
    result["tool_result_bytes"] = sum(r["source_bytes"] for r in rows)
    result["by_order"] = {}
    for rep in (0, 1):
        selected = [r for r in rows if r["rep"] == rep]
        result["by_order"][str(rep)] = dict(Counter(x["outcome"] for x in selected))
    result["missed_tasks"] = sorted({r["task_id"] for r in rows if not r["passed"]})
    return result


def compare(rows, pairs_file=None, *, arms=ARMS, baseline="copy", candidate="reference"):
    records = stats.pairs(rows, baseline, candidate)
    if (
        len(rows) != (len(arms) + 1) * len(records)
        or len(records) != len({a["task_id"] for a, _ in records}) * 2
    ):
        raise ValueError("incomplete pairs")
    if pairs_file is not None:
        pairs_file.write_text(json.dumps(stats.matched(records)) + "\n")
    arms = {k: summarize([x for x in rows if x["arm"] == k]) for k in (*arms, "checked")}
    comparison = stats.compare(records)
    strict = compare_results(stats.matched(records), compact=True, by_order=True, strict_tasks=True)
    # Literal agreement shares the copy traces and adds no measured inference.
    # No timing claim for the offline verification step.
    guarded = stats.pairs(rows, "checked", candidate)
    deltas = {
        name: sum(fn(a, b) for a, b in guarded)
        for name, fn in {
            "gained": lambda a, b: b["passed"] and not a["passed"],
            "lost": lambda a, b: a["passed"] and not b["passed"],
        }.items()
    }
    absent = sum(a["kind"] == "missing" for a, _ in records)
    reliability = (
        not arms[candidate]["unsafe"]
        and not comparison["lost"]
        and not comparison["extra_turns"]
        and not deltas["lost"]
    )
    speed = all(
        comparison[k]["time_saving"] > 0 and (comparison[k]["time_ci"] or [0])[0] > 0
        for k in ("all", "same")
        if comparison[k]["time_saving"] is not None
    )
    speed = speed and all(comparison[k]["time_ci"] for k in ("all", "same"))
    return dict(
        tasks=len(records) // 2,
        arms=arms,
        always_A=dict(correct=len(records) - absent, held=absent, wrong=0),
        compared=comparison,
        versus_literal=deltas,
        strict=strict,
        reliability=reliability,
        speed=speed,
    )


def sensitivity(rows, meta, *, after=False):
    """Post-run check. Use only tasks wholly inside an uninterrupted session."""
    measured = [row for row in rows if row["arm"] != "checked"]
    sessions = meta["sessions"]
    excluded = measured[: sessions[-1]["start"]] if after else measured[sessions[1]["start"] :]
    restored = {row["task_id"] for row in excluded if row["group"] == "new"}
    records = stats.pairs(
        [row for row in rows if row["task_id"] not in restored and row["group"] == "new"],
        "copy",
        "reference",
    )
    if not records:
        return None
    matched = stats.change(records)
    return dict(
        removed=len(restored),
        retained=len(records) // 2,
        time_saving=matched["time_saving"],
        time_ci=matched["time_ci"],
        token_saving=matched["token_saving"],
        copy=matched["base"]["ok"],
        reference=matched["candidate"]["ok"],
    )


def report(path, model, pairs_dir=None):
    meta, rows = read_data(path, model)
    data = meta | {"groups": {}}
    if pairs_dir is not None:
        pairs_dir.mkdir(parents=True, exist_ok=True)
    for group in ("regression", "new"):
        chosen = [r for r in rows if r["group"] == group]
        pairs_file = pairs_dir / f"{model}-{group}.json" if pairs_dir else None
        data["groups"][group] = compare(chosen, pairs_file)
    if len(meta["sessions"]) > 1:
        data["before_restart"] = sensitivity(rows, meta)
        data["after_restart"] = sensitivity(rows, meta, after=True)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=sorted(MODEL_HASHES), required=True)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--pairs", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = args.input or ROOT / args.model
    data = report(path, args.model, args.pairs)
    dest = path / "summary.json"
    if args.write:
        dest.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    elif not equal(json.loads(dest.read_text()), data):
        raise SystemExit("summary differs")
    for group, d in data["groups"].items():
        print(args.model, group, d["tasks"], "reliability", d["reliability"], "speed", d["speed"])
        for k, a in d["arms"].items():
            print(k, a["ok"], a["errors"], a["tokens"], a["elapsed_seconds"])
        for k in ("all", "same"):
            part = d["compared"][k]
            print(k, part["time_saving"], part["time_ci"], part["token_saving"])


if __name__ == "__main__":
    main()
