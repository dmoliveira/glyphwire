"""Replay the balanced column-name experiment, including the first submitted edit."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from glyphwire._json import dump, load

from ..agents.report import compare
from ..paths.report import aggregate
from ..paths.report import replay as replay_tools
from ..stats import pairs, saving
from .projects import REPORTS, TASKS, files
from .study import ARMS, MODELS, Project, schedule

OUT = Path("results/columns")
ARCHIVE = "47fc70f339a4f8eda4d8c5746a30ddcfd3ecb4aae1bc87cc699174cef2241d23"


def replay(row):
    r = replay_tools(row, Project, metadata=("columns",))
    errors = [e for item in r["log"] for e in item.get("first_errors", [])]
    missing = REPORTS[TASKS[r["task"]]][r["task"]][-1]
    return r | dict(
        missing=missing,
        unknown_column=any("no such column" in e.lower() for e in errors),
        extra_writes=max(r["writes"] - 1, 0),
    )


def summarize(rows):
    result = aggregate(rows, ARMS, [ARMS])
    for arm in ARMS:
        group = [r for r in rows if r["arm"] == arm]
        values = result["totals"][arm]
        for field in ("unknown_column", "extra_writes"):
            values[field] = sum(r[field] for r in group)
    return result


def compare_model(rows):
    result = compare(rows, *ARMS)
    result.pop("verdict")
    matched = pairs(rows, *ARMS)
    for field, up in (("first_wins", True), ("first_losses", False)):
        result[field] = [
            a["task"] for a, b in matched if b["first_correct"] == up and a["first_correct"] != up
        ]
    result["gate"] = (
        result["gate"]
        and len(result["first_wins"]) > len(result["first_losses"])
        and all(
            result[g]["candidate"]["uncached_input"] <= result[g]["base"]["uncached_input"]
            for g in ("all", "same")
        )
    )
    return result | summarize(rows)


def analyze(raw):
    rows = []
    for plan, line in zip(schedule(), raw.splitlines(), strict=True):
        row = load(line.decode())
        if not plan.items() <= row.items() or row["seconds"] <= 0:
            raise ValueError("unexpected schedule or timing")
        rows.append(replay(row))
    models = {m: compare_model([r for r in rows if r["model"] == m]) for m in MODELS}
    by_need = {
        key: summarize([r for r in rows if bool(r["missing"]) == needed])
        for key, needed in (("absent", True), ("visible", False))
    }
    omitted = {}
    for issue in TASKS:
        times = [
            sum(r["seconds"] for r in rows if r["arm"] == a and r["task"] != issue) for a in ARMS
        ]
        omitted[issue] = saving(*times)
    return dict(
        sha256=sha256(raw).hexdigest(),
        **summarize(rows),
        models=models,
        by_need=by_need,
        omit_one_issue_time_saving=omitted,
    ), rows


def render(report, rows):
    tasks = {}
    for task, table in TASKS.items():
        path, issue, _, _, missing = REPORTS[table][task]
        packet = load(Project(task, "columns").call("run_tests", {}))
        tasks[task] = dict(
            table=table,
            path=path,
            issue=issue,
            before=files(table, task)[path],
            names=packet["columns"][table],
            missing=missing,
        )
    keys = "task model arm pos passed first_correct schema_first log turns seconds prompt_tokens cached_prompt_tokens output".split()
    payload = dict(
        tasks=tasks,
        models={
            m: dict(totals=r["totals"], ci=r["all"]["time_ci"], extra=len(r["extra_turns"]))
            for m, r in report["models"].items()
        },
        totals=report["totals"],
        by_need=report["by_need"],
        trials=[{k: r[k] for k in keys} for r in rows],
    )
    return (
        Path(__file__)
        .with_name("explorer.html")
        .read_text()
        .replace("__D3__", (Path(__file__).parents[1] / "vendor/d3.min.js").read_text())
        .replace("__DATA__", dump(payload).replace("<", r"\u003c"))
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path, nargs="?", default=OUT / "trials.jsonl")
    parser.add_argument("--html", type=Path)
    args = parser.parse_args()
    raw = args.archive.read_bytes()
    if (
        args.archive.resolve() == (OUT / "trials.jsonl").resolve()
        and sha256(raw).hexdigest() != ARCHIVE
    ):
        raise ValueError("archive changed")
    report, rows = analyze(raw)
    if args.html:
        args.html.write_text(render(report, rows))
    print(json.dumps(report, indent=2))
