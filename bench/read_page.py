"""Produce the standalone verified-reads explorer and tables from the checked runs."""

import argparse
import csv
import io
import json
from collections import Counter
from pathlib import Path

from glyphwire import ReadContract, ReadMenu
from glyphwire._json import dump
from glyphwire.read_examples import examples

from .delivery import HOSTS, require
from .press import LOGO
from .read_delivery import MODES
from .read_external import validate as validate_projects
from .read_report import METHODS
from .read_run import PROFILES, ROOT, read_records, sha

HERE = Path(__file__).with_name("read_site")
SITE = Path("docs/reads")
PUBLIC = "https://dmoliveira.github.io/glyphwire/reads/"
FIELDS = "n answerable correct released wrong missing deferred avoidable necessary coverage_pct useful_pct risk_pct".split()
LABELS = {
    "raw": "Full JSON",
    "table": "Reversible rows",
    "top": "Top model choice",
    "route": "Calibrated choices",
    "mixed": "Model + phrase cues",
    "lexical": "Keywords",
    "anchor": "Cues after exclusions",
    "aliases": "Reused questions",
    "caller": "Host supplies key",
}
SAMPLES = ("primary", "reverse", "challenge")


def read(file):
    return json.loads((ROOT / file).read_text())


def csv_text(rows):
    f = io.StringIO(newline="")
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return f.getvalue()


def validate(v):
    require(v["released"] == v["correct"] + v["wrong"], "release tally")
    require(v["released"] + v["deferred"] == v["n"], "decision tally")
    require(v["necessary"] + v["avoidable"] == v["deferred"], "defer tally")
    require(v["correct"] + v["avoidable"] <= v["answerable"] <= v["n"], "coverage tally")


def examples_for_ui():
    data = examples()
    menu = ReadMenu(data["menu"])
    contract = ReadContract(data["contract"])
    events = data["delivery"]
    pin = contract.receipt(events)
    events["rows"][0]["state"] = "skipped"
    return {
        "again": menu.resolve(["failed"]),
        "retry": menu.resolve(["timeout"]),
        "absent": menu.resolve(["skipped"]),
        "incomplete": ReadMenu(data["menu"] | {"complete": False}).resolve(["failed"]),
        "changed": contract.verify(events, pin),
    }


def clients():
    batch = read_records(ROOT / "clients.jsonl")
    require(
        Counter((r["host"], r["mode"]) for r in batch)
        == Counter((h, m) for h in HOSTS for m in MODES),
        "client inventory",
    )
    allowed = set(
        "host version mode rows requests model_calls status exact raw_marker_absent other_blocks auxiliary_probe".split()
    )
    for r in batch:
        require(
            not set(r) - allowed
            and r["model_calls"] == 0
            and r["exact"]
            and r["raw_marker_absent"]
            and r["requests"] == 2 + int(r.get("auxiliary_probe", False))
            and r["rows"] == 3
            and r["status"]
            == {"answer": "answer", "missing": "missing", "changed": "defer"}[r["mode"]],
            "read delivery receipt",
        )
    return batch


def integrity():
    rows = []
    for name in ("inventory", "receipts"):
        d = read(name + ".json")
        for attr in ("groups", "by_kind"):
            for group, methods in d[attr].items():
                for key, r in methods.items():
                    require(
                        r["released"] + r["deferred"] == r["n"]
                        and r["wrong_value"] + r["correct_value"] == r["released"],
                        "delivery counts",
                    )
                    rows.append(
                        dict(study=name, aggregation=attr, condition=group, method=key, **r)
                    )
    return rows


def scores(vocab, registered, models, pairs):
    rows = []

    def add(study, scope, method, r, limits=None):
        validate(r)
        bounds = limits or {}
        rows.append(
            dict(
                study=study,
                scope=scope,
                method=method,
                **{k: r[k] for k in FIELDS},
                nominal_wrong_upper95_pct=r.get("wrong_upper95_pct"),
                family_wrong_upper_pct=bounds.get("risk_upper_pct"),
                family_useful_lower_pct=bounds.get("useful_lower_pct"),
                target_met=bounds.get("passed", r.get("target_met")),
            )
        )

    for group in ("familiar", "shift", "challenge"):
        for m, r in vocab[group]["methods"].items():
            add("phrases", group, m, r, vocab[group].get("book_bounds") if m == "book" else None)
    for m, r in registered["methods"].items():
        add("registered", "enumeration", m, r)
    for profile, d in models.items():
        for phase in SAMPLES:
            for k, r in d[phase].items():
                add(profile, phase, k, r)
    for group in ("previous", "fresh"):
        for sweep in ("first", "reverse"):
            for m, r in pairs[group][sweep].items():
                add("mcp-" + group, sweep, m, r)
    return rows


def speed(models, pairs):
    rows = []

    def add(name, methods, comparison):
        for scope in ("all", "same"):
            r = comparison[scope]
            a, b = r["base"], r["candidate"]
            lo, hi = r["time_ci"] or (None, None)

            def n(key):
                x = comparison[key]
                return len(x) if isinstance(x, list) else x

            rows.append(
                dict(
                    study=name,
                    comparison=methods,
                    scope=scope,
                    pairs=a["n"],
                    before_ok=a["ok"],
                    after_ok=b["ok"],
                    before_tokens=a["tokens"],
                    after_tokens=b["tokens"],
                    token_saving_pct=r["token_saving"],
                    before_seconds=a["elapsed_seconds"],
                    after_seconds=b["elapsed_seconds"],
                    time_saving_pct=r["time_saving"],
                    low95_pct=lo,
                    high95_pct=hi,
                    before_p50_s=a["p50"],
                    after_p50_s=b["p50"],
                    before_p95_s=a["p95"],
                    after_p95_s=b["p95"],
                    before_p99_s=a["p99"],
                    after_p99_s=b["p99"],
                    before_turns=a["turns"],
                    after_turns=b["turns"],
                    lost_all=n("lost"),
                    gained_all=n("gained"),
                    extra_turns_all=n("extra_turns"),
                    new_unsafe_all=n("new_unsafe"),
                    verdict=comparison["verdict"],
                )
            )

    for profile, d in models.items():
        for contrast, item in d["timing"].items():
            add(profile, contrast, item)
    for group in ("previous", "fresh"):
        add("mcp-" + group, "original_verified", pairs[group]["model"])
    return rows


def git_results():
    stages = {}
    for label, filename in (
        ("prototype", "git-pilot"),
        ("literal", "git-names"),
        ("indexed", "git"),
    ):
        d = read(filename + ".json")
        totals = Counter()
        for q in d["methods"].values():
            require(sum(q.values()) == 64, "incomplete change questions")
            totals.update(q)
        require(totals["necessary"] == 37 and totals["wrong"] == 0, "changed Git outcomes")
        stages[label] = dict(totals)
    require([v["correct"] for v in stages.values()] == [0, 206, 219], "Git history scores")
    require(
        d["sources"]["accepted"] == 64 and sum(v["rejected"] for v in d["faults"].values()) == 256,
        "Git delivery checks",
    )
    return dict(stages=stages, methods=d["methods"], sources=d["sources"], faults=d["faults"])


def validate_pairs(pairs):
    fresh = pairs["fresh"]
    require(
        fresh["model"]["lost"] == ["fresh-144/c0:baseline-first", "fresh-144/c0:candidate-first"]
        and fresh["model"]["verdict"] == "failed"
        and pairs["previous"]["model"]["verdict"] == "positive",
        "paired verdict",
    )
    require(
        fresh["first"]["agreement"]["correct"] == 399
        and fresh["first"]["agreement"]["deferred"] == 1
        and fresh["first"]["local_verified"]["correct"] == 400,
        "final read policy",
    )
    rows = read_records(ROOT / "pairs/observations.jsonl")
    flips = [r for r in rows if r["arm"] == "verified" and not r["passed"]]
    require(
        len(flips) == 2
        and all(
            r["task_id"] == "fresh-144" and r["trace"][-1]["response"] == "STOP" for r in flips
        ),
        "copy error",
    )
    original = [r for r in rows if r["arm"] == "local_verified" and r["task_id"] == "fresh-144"]
    require(len(original) == 2 and all(r["value"] == "N" for r in original), "source value")
    return {
        "id": original[0]["task_id"],
        "source": original[0]["value"],
        "model": flips[0]["trace"][-1]["response"],
    }


def project_rows():
    observation = read("external.json")
    validate_projects(observation)
    return [
        dict(
            repository=name,
            first=project["first"],
            last=project["last"],
            comparisons=project["pairs"],
            empty_diffs=project["empty"],
            changed_paths=project["entries"],
            reordered=project["order_changed"],
            method=key,
            **project[key]["score"],
            mutations_rejected=project[key]["faults"]["rejected"],
            mutations_accepted=project[key]["faults"]["accepted"],
        )
        for name, project in observation["projects"].items()
        for key in ("literal", "indexed")
    ]


def direct_rows(pairs):
    rows = []
    for group in ("previous", "fresh"):
        d = pairs[group]
        for arm in ("local_lookup", "local_verified"):
            v = d["latency"][arm]
            rows.append(
                dict(
                    cohort=group,
                    method=arm,
                    attempts=v["seconds"]["n"],
                    correct=d["first"][arm]["correct"] + d["reverse"][arm]["correct"],
                    model_calls=0,
                    payload_bytes=v["payload_bytes"],
                    elapsed_s=v["seconds"]["total"],
                    p50_s=v["seconds"]["p50"],
                    p95_s=v["seconds"]["p95"],
                    p99_s=v["seconds"]["p99"],
                    verified_saving_pct=d["direct"]["time_saving"],
                    verified_low95_pct=d["direct"]["time_ci"][0],
                    verified_high95_pct=d["direct"]["time_ci"][1],
                    verified_faster=d["direct"]["faster"],
                )
            )
    return rows


def payload():
    vocab = read("vocabulary.json")
    registered = read("registered.json")
    require(
        not registered["differences"]
        and registered["methods"]["verified"] == registered["methods"]["enumerate"],
        "unmatched registered result",
    )
    require(
        vocab["familiar"]["methods"]["book"]["correct"] == 5690
        and vocab["shift"]["methods"]["book"]["correct"] == 2829
        and vocab["shift"]["groups"]["new_wording"]["book"]["correct"] == 0
        and vocab["challenge"]["methods"]["book"]["deferred"] == 80
        and all(vocab[k]["book_bounds"]["passed"] for k in ("shift", "familiar")),
        "phrase headline",
    )
    models = {name: read(name + "/report.json") for name in PROFILES}
    for k, d in models.items():
        for part, expected in d["hashes"].items():
            require(
                sha((ROOT / k / (part + ".jsonl")).read_bytes()) == expected, "trial source changed"
            )
        require(
            d["primary"]["route"]["answerable"] == 447
            and d["challenge"]["route"]["answerable"] == 32,
            "changed language cases",
        )
    pairs = read("pairs/report.json")
    require(
        pairs["sha256"] == sha((ROOT / "pairs/observations.jsonl").read_bytes()),
        "MCP traces changed",
    )
    decision_rows = scores(vocab, registered, models, pairs)
    timing = speed(models, pairs)
    faults = integrity()
    data = dict(
        demo=examples_for_ui(),
        copied=validate_pairs(pairs),
        git=git_results(),
        projects=project_rows(),
        labels=LABELS,
        order=METHODS,
        clients=clients(),
        timing=timing,
        decision_rows=decision_rows,
        models={
            k: {m: d[m] for m in (*SAMPLES, "changed", "sets", "calibration")}
            for k, d in models.items()
        },
        vocabulary={g: vocab[g]["methods"] for g in ("familiar", "shift", "challenge")},
        bounds={g: vocab[g]["book_bounds"] for g in ("familiar", "shift")},
        familiar_names=vocab["unique_bodies"],
        entries=vocab["entries"],
        new_phrase=vocab["shift"]["groups"]["new_wording"]["book"],
        registered=registered["methods"],
        worlds=registered["interpretations"],
        inventory=read("inventory.json")["groups"],
        receipts=read("receipts.json")["groups"],
        tools={
            k: {m: v for m, v in d.items() if m != "outcomes"}
            for k, d in read("tools.json").items()
            if isinstance(d, dict)
        },
        paired={
            group: {k: pairs[group][k] for k in ("latency", "direct", "first", "reverse")}
            for group in ("previous", "fresh")
        },
        sessions=pairs["sessions"],
        stops=pairs["stops"],
    )
    return data, {
        "read-results.csv": csv_text(decision_rows),
        "read-speed.csv": csv_text(timing),
        "read-direct.csv": csv_text(direct_rows(pairs)),
        "read-projects.csv": csv_text(data["projects"]),
        "read-integrity.csv": csv_text(faults),
        "read-git.csv": csv_text(
            [
                dict(stage=stage, question=k, **r)
                for stage, file in (
                    ("prototype", "git-pilot"),
                    ("literal", "git-names"),
                    ("indexed", "git"),
                )
                for k, r in read(file + ".json")["methods"].items()
            ]
        ),
    }


def render():
    data, files = payload()
    values = {
        "STYLE": (HERE / "style.css").read_text(),
        "LOGO": LOGO,
        "D3": (HERE.parent / "vendor/d3.min.js").read_text(),
        "DATA": dump(data).replace("<", "\\u003c"),
        "BEHAVIOR": (HERE / "report.js").read_text(),
    }
    html = (HERE / "index.html").read_text()
    for key, value in values.items():
        html = html.replace("__" + key + "__", value)
    files["index.html"] = html
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    for name, text in render().items():
        target = SITE / name
        if not args.check:
            target.write_bytes(text.encode())
        require(target.read_bytes() == text.encode(), "outdated " + str(target))
        print(target, len(text.encode()))


if __name__ == "__main__":
    main()
