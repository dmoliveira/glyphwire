"""Lock one checked format on older probes before evaluating any transfer cases."""

import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

from examples.reply_profile import PROMPTS, Trial, choose, finish
from glyphwire._json import dump

from . import echo_cases, finish_cases, profile_cases
from .delivery import require
from .finish_report import ROOT, compare, equal, read_data, replay
from .finish_run import run
from .read_paired_run import packet
from .read_run import MODEL_HASHES


def development():
    buckets = defaultdict(list)
    for tasks in finish_cases.cohorts().values():
        for t in tasks:
            buckets[t.family, finish_cases.truth(t)["status"]].append(t)
    require(len(buckets) == 8, "need four task families with both outcomes")
    selected = {}
    for batch in buckets.values():
        ordered = sorted(
            batch, key=lambda t: hashlib.sha256(("preflight-1/" + t.key).encode()).digest()
        )
        for t in ordered[:8]:
            selected[t.key] = t
    require(len(selected) == 64, "incomplete probe set")
    return selected


def prepare(model):
    tasks = development()
    profiles = {}
    observations = {}
    common = None
    for arm, design in (("reference", finish_cases), ("echo", echo_cases)):
        base = ROOT / (model if arm == "reference" else "echo-" + model)
        summary = json.loads((base / "summary.json").read_bytes())
        raw = (base / "observations.jsonl").read_bytes()
        env = summary["environment"]
        require(
            env[arm] == PROMPTS[arm] and env["model_sha256"] == MODEL_HASHES[model],
            "prompt or profile",
        )
        runtime = {k: env[k] for k in ["model", "model_sha256", "build", "client", "parameters"]}
        require(common is None or runtime == common, "runtime mismatch")
        common = runtime
        require(hashlib.sha256(raw).hexdigest() == summary["sha256"], "old evidence changed")
        records = []
        elapsed = 0
        for (t, planned), line in zip(
            design.sequence(design.cohorts()), raw.splitlines(), strict=True
        ):
            if t.key not in tasks or planned["arm"] != arm or planned["rep"] != 0:
                continue
            r = json.loads(line)
            require(t == tasks[t.key], "changed probe")
            replay(t, planned, r, packet(t, "verified"))
            turn = r["trace"][0]
            code = turn["response"].strip(" \t\r\n") if turn["stop"] == "stop" else None
            truth = finish_cases.truth(t)
            records.append(Trial(t.key, truth["status"], code, turn["input"] + turn["output"]))
            elapsed += r["elapsed_ns"]
        profiles[arm] = records
        observations[arm] = dict(
            n=len(records),
            correct=sum(r.code == {"answer": "A", "missing": "M"}[r.expected] for r in records),
            tokens=sum(r.tokens for r in records),
            seconds=elapsed / 1e9,
            sha256=summary["sha256"],
        )
    return dict(
        probes=sorted(tasks),
        runtime=common,
        selected=choose(profiles),
        probes_by_method=observations,
    )


def report(base, model, locked, folder=None):
    metadata, rows = read_data(base, model, profile_cases)
    method = locked["selected"]
    require(method in PROMPTS, "no protocol qualified")
    require(
        all(equal(v, metadata["environment"][k]) for k, v in locked["runtime"].items()),
        "runtime changed",
    )
    tasks = {t.key: t for t in profile_cases.cohorts()["new"]}
    for r in rows:
        if r["arm"] == method:
            # Recheck integration against the actual stored result for this lookup.
            expected = finish_cases.truth(tasks[r["task_id"]])
            turn = r["trace"][0]

            def provider(prompt, tool, alphabet, record=turn, source=expected):
                require(
                    prompt == PROMPTS[method] and alphabet == ("A", "M", "H"), "protocol mismatch"
                )
                text = (
                    source["status"]
                    if method == "reference"
                    else {"answer": "A", "missing": "M"}[source["status"]]
                )
                require(tool == text, "changed tool message")
                return record["response"], record["stop"]

            value = finish(expected, method, provider)
            require(
                equal(value, expected) if r["passed"] else value["status"] == "defer",
                "host adapter differs",
            )
    pair_file = None
    if folder:
        folder.mkdir(exist_ok=True, parents=True)
        pair_file = folder / f"{model}-profile.json"
    result = compare(rows, pair_file, arms=profile_cases.ARMS, baseline="copy", candidate=method)
    arms = result["arms"]
    probes = locked["probes_by_method"]
    overhead = {k: sum(p[k] for p in probes.values()) for k in ("n", "tokens", "seconds")}
    summary = {}
    for field, setup in (("tokens", "tokens"), ("elapsed_seconds", "seconds")):
        unit = (arms["copy"][field] - arms[method][field]) / arms["copy"]["n"]
        summary[field] = dict(
            including_screen=arms[method][field] + overhead[setup],
            break_even=math.ceil(overhead[setup] / unit) if unit > 0 else None,
        )
    return metadata | dict(
        selected=method,
        screen=overhead,
        cost=summary,
        comparison=result,
        profile_sha256=hashlib.sha256(dump(locked).encode()).hexdigest(),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", choices=sorted(MODEL_HASHES), required=True)
    p.add_argument("--prepare", action="store_true")
    p.add_argument("--run", type=Path)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--write", action="store_true")
    p.add_argument("--input", type=Path)
    p.add_argument("--pairs", type=Path)
    a = p.parse_args()
    model = a.model
    locked = prepare(model)
    print("preflight", model, locked["selected"], locked["probes_by_method"], flush=True)
    path = ROOT / ("profile-" + model)
    if a.prepare:
        if path.exists() or a.run or a.write or a.input:
            p.error("prepare only before the new experiment")
        dest = ROOT / ("plan-" + model + ".json")
        with dest.open("x") as out:
            out.write(json.dumps(locked, indent=2, sort_keys=True) + "\n")
        return
    require(
        equal(locked, json.loads((ROOT / ("plan-" + model + ".json")).read_bytes())),
        "selection changed",
    )
    if a.run:
        if a.input or a.write or a.pairs:
            p.error("report separately")
        run(a.run, False, a.resume, model, profile_cases)
        return
    base = a.input or path
    data = report(base, model, locked, a.pairs)
    dest = base / "summary.json"
    if a.write:
        dest.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    else:
        require(equal(data, json.loads(dest.read_bytes())), "transfer report differs")
    r = data["comparison"]
    print("profile", model, data["selected"], "reliability", r["reliability"], "speed", r["speed"])
    for k, x in r["arms"].items():
        print(k, x["ok"], x["errors"], x["tokens"], x["elapsed_seconds"])
    print("screen", data["screen"], data["cost"])
    for group in ("all", "same"):
        v = r["compared"][group]
        print(group, v["time_saving"], v["time_ci"], v["token_saving"])


if __name__ == "__main__":
    main()
