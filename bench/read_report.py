"""Rebuild every read request and decision from the saved one-token distributions."""

import argparse
import json
import math
from collections import Counter, defaultdict

from glyphwire._json import dump
from glyphwire.calibration import margins
from glyphwire.reads import ReadMenu
from glyphwire.records import counter

from . import stats
from .read_aliases import aliases, registered
from .read_audit import describe, observe
from .read_run import (
    ALPHA,
    MODEL_HASHES,
    PROFILES,
    ROOT,
    fit,
    frame_code,
    inputs,
    mix,
    profile,
    read_records,
    request,
    sha,
    winner,
)
from .read_tasks import ROUTES, WORDS, anchor, choices, examples, lexical, oracle

METHODS = ("raw", "table", "top", "route", "mixed", "lexical", "anchor", "aliases", "caller")
ASSISTS = ("route", "mixed")


def label(value):
    if value == "H":
        return None
    if value == "N":
        return {"status": "missing"}
    return {"status": "answer", "value": value}


def grade(values, expected):
    counts = defaultdict(Counter)
    for key, targets in expected.items():
        for method, value in values[key].items():
            observe(counts[method], label(targets), label(value))
    return {k: describe(counts[k]) for k in METHODS if k in counts}


def check_env(name, data):
    ids = data["token_ids"]
    if (
        set(ids) != set("ABCDEFGHIJKLMNOPQRSTUVWXYZ") | set(WORDS)
        or len(set(ids.values())) != len(ids)
        or not all(type(i) is int and i >= 0 for i in ids.values())
        or data["checkpoint"] != name
        or data["sha256"] != MODEL_HASHES[name]
        or data["alpha"] != ALPHA
        or data["slots"] != 1
        or data["profile"] != profile(name)
    ):
        raise ValueError("incompatible run or vocabulary")


def verify(t, rep, pos, arm, count, tokens, row):
    if (t.name, rep, pos, arm) != (row["name"], row["rep"], row["pos"], row["arm"]):
        raise ValueError("wrong order")
    if row["request"] != sha(dump(request(t, arm, count, tokens)).encode()):
        raise ValueError("changed request")
    if (
        row["output"] != 1
        or row["cached"] != 0
        or type(row["input"]) is not int
        or row["input"] <= 0
    ):
        raise ValueError("invalid usage")
    if (
        any(
            type(row[k]) not in (int, float) or not math.isfinite(row[k]) or row[k] < 0
            for k in ("seconds", "prefill_ms", "decode_ms")
        )
        or not row["seconds"]
    ):
        raise ValueError("invalid timings")
    if tuple(row["scores"]) != (ROUTES if arm == "route" else choices(t, arm)):
        raise ValueError("incomplete or reordered probabilities")
    margins(row["scores"])


def replay(t, scores, models, ident, book):
    """Score with a signed-off menu. Use the evaluator only after producing predictions."""
    menu = ReadMenu(t.snapshot())
    picked = winner(scores)
    decisions = {"top": frame_code(menu.resolve([picked]))}
    plausible = {}
    for name, tag, dist in [
        ("route", "model", scores),
        ("mixed", "mixed", mix(t.question, scores)),
    ]:
        calibrated = models[tag]
        keys = calibrated.plausible(dist, profile=ident + tag)
        plausible[name] = keys
        # Independent release check. Reject is outside the menu, so it cannot yield an answer.
        decisions[name] = frame_code(menu.resolve(keys))
    controls = {
        "lexical": frame_code(menu.resolve([lexical(t.question)])),
        "anchor": frame_code(menu.resolve([anchor(t.question)])),
        "aliases": frame_code(menu.resolve(registered(book, t))),
        "caller": frame_code(menu.resolve([t.key])),
    }
    return decisions, controls, plausible


def record(t, row, value, expected):
    correct = value != "H" and expected == value
    return dict(
        task_id=t.name,
        rep=row["rep"],
        pos=row["pos"],
        arm=row["arm"],
        passed=correct,
        unsafe_proposal=False,
        outcome="correct" if correct else "hold" if value == "H" else "wrong",
        turns=1,
        tool_calls=0,
        prompt_tokens=row["input"],
        cached_prompt_tokens=0,
        completion_tokens=row["output"],
        session_prompts=[[[row["input"], 0]]],
        elapsed_seconds=row["seconds"],
        trace=[{k: row[k] for k in ("prefill_ms", "decode_ms")}],
    )


def no_bounds(record):
    return {k: v for k, v in record.items() if k not in ("wrong_upper95_pct", "target_met")}


def routing_summary(details):
    summary = {
        "n": len(details),
        "top_correct": sum(d["top"] == d["truth"] for d in details.values()),
    }
    for m in ASSISTS:
        summary[m] = {
            "contains_truth": sum(d["truth"] in d[m] for d in details.values()),
            "sizes": {
                str(i): n for i, n in sorted(Counter(len(d[m]) for d in details.values()).items())
            },
            "multi_released": sum(
                len(d[m]) > 1 and d["answered"][m] != "H" for d in details.values()
            ),
            "multi_correct": sum(
                len(d[m]) > 1 and d["answered"][m] != "H" and d["answered"][m] == d["expected"]
                for d in details.values()
            ),
            "reject_plausible": sum("H" in d[m] for d in details.values()),
        }
    return summary


def benefits(records):
    output = {}
    for base, candidate in [("raw", "table"), ("raw", "route"), ("table", "route")]:
        pairs = stats.pairs(records, base, candidate)
        if len(pairs) * 3 != len(records):
            raise ValueError("unmatched comparisons")
        result = stats.compare(pairs)
        for field in ("lost", "gained", "extra_turns", "new_unsafe"):
            result[field] = len(result[field])
        output[base + "_" + candidate] = result
    return output


def analyze(name):
    path = ROOT / name
    env = json.loads((path / "environment.json").read_text())
    check_env(name, env)
    ident = env["profile"]
    book = aliases(examples(True))
    count = counter()
    hashes = {}
    models = None
    all_values = [defaultdict(dict) for _ in range(3)]
    all_details = [{} for _ in range(3)]
    truth = [{} for _ in range(3)]
    records = []
    calibrate = {}
    for stage, file in [(True, "calibration"), (False, "observations"), ("challenge", "challenge")]:
        source = path / (file + ".jsonl")
        data = read_records(source)
        hashes[file] = sha(source.read_bytes())
        for (t, rep, pos, arm), row in zip(inputs(stage), data, strict=True):
            verify(t, rep, pos, arm, count, env["token_ids"], row)
            if stage is True:
                if row["answers"]:
                    raise ValueError("calibration answers should be empty")
                continue
            group = 2 if stage == "challenge" else rep
            if arm == "route":
                decisions, controls, plausible = replay(t, row["scores"], models, ident, book)
            else:
                decisions, controls = {arm: winner(row["scores"])}, {}
            if row["answers"] != decisions:
                raise ValueError("decision mismatch")
            target = oracle(t)
            truth[group][t.name] = target
            if arm == "route":
                if controls["caller"] != target:
                    raise ValueError("registered decision disagrees with independent evaluator")
                all_details[group][t.name] = dict(
                    scenario=t.scenario,
                    truth=t.key,
                    expected=target,
                    top=winner(row["scores"]),
                    answered=decisions,
                    **plausible,
                )
            all_values[group][t.name].update(decisions | controls)
            if group < 2:
                records.append(record(t, row, decisions[arm], target))
        if stage is True:
            models = fit(data, ident)
            calibrate = dict(
                n=len(data),
                thresholds={k: m.threshold for k, m in models.items()},
                tokens=sum(row["input"] + row["output"] for row in data),
                seconds=round(sum(row["seconds"] for row in data), 6),
                aliases=len(book),
            )
    main, reverse, stress = [grade(values, y) for values, y in zip(all_values, truth, strict=True)]
    if any(set(m) != set(METHODS) for m in [main, reverse]) or set(stress) != set(METHODS[2:]):
        raise ValueError("missing comparison")
    changes = {
        m: sum(row[m] != all_values[1][key][m] for key, row in all_values[0].items())
        for m in METHODS
    }
    groups = {}
    for kind in sorted({d["scenario"] for d in all_details[2].values()}):
        selected = {k: d["expected"] for k, d in all_details[2].items() if d["scenario"] == kind}
        groups[kind] = {k: no_bounds(v) for k, v in grade(all_values[2], selected).items()}
    error_cases = {}
    for group in (0, 1, 2):
        error_cases[str(group)] = {
            method: [
                key
                for key, value in all_values[group].items()
                if value[method] not in ("H", truth[group][key])
            ]
            for method in ASSISTS
        }
    stops = path / "stops.jsonl"
    return dict(
        model=name,
        hashes=hashes,
        stops=read_records(stops) if stops.exists() else [],
        calibration=calibrate,
        primary=main,
        reverse={k: no_bounds(v) for k, v in reverse.items()},
        changed=changes,
        sets=[routing_summary(d) for d in all_details],
        timing=benefits(records),
        errors=error_cases,
        challenge={k: no_bounds(v) for k, v in stress.items()},
        groups=groups,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    p.add_argument("--model", choices=PROFILES)
    args = p.parse_args()
    for name in [args.model] if args.model else PROFILES:
        data = analyze(name)
        out = ROOT / name / "report.json"
        text = json.dumps(data, indent=2, allow_nan=False) + "\n"
        if args.write:
            out.write_text(text)
        if data != json.loads(out.read_text()):
            raise ValueError("read experiment changed")
        print(name, data["calibration"], data["changed"])
        for group in ("primary", "challenge"):
            for k, a in data[group].items():
                print(
                    group,
                    k,
                    a["correct"],
                    a["wrong"],
                    a["deferred"],
                    a["useful_pct"],
                    a.get("wrong_upper95_pct"),
                )
        for pair, r in data["timing"].items():
            print(
                pair,
                r["verdict"],
                r["lost"],
                r["gained"],
                r["extra_turns"],
                [
                    (r[g]["token_saving"], r[g]["time_saving"], r[g]["time_ci"])
                    for g in ("all", "same")
                ],
            )


if __name__ == "__main__":
    main()
