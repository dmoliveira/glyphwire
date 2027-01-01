"""Replay and score matched sessions. No provider or tokenizer required."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from glyphwire._json import dump, load

from ..agents.grid import unpack
from ..agents.report import compare, score
from ..agents.study import TOOLS, digest
from ..stats import pairs, saving
from .projects import PUBLIC, REPORTS, TASKS, files
from .study import ARMS, MODELS, Project, schedule

OUT = Path("results/paths")
ARCHIVE = "f85a9a46ffa943a42e9589d4797c1a8522a7a339795efff709086fa4dfc445f5"
PAIRS = (("full", "paths"), ("full", "source"), ("source", "paths"))


def replay(row, project=Project, *, metadata=()):
    ws = project(row["task"], row["arm"])
    schemas = {t["name"]: set(t["inputSchema"]["required"]) for t in TOOLS}
    if row["calls"] != len(row["actions"]) or row["calls"] > 16:
        raise ValueError("call count mismatch")
    first = None
    schema_first = False
    reads = 0
    invalid = 0
    writes = 0
    log = []
    for i, a in enumerate(row["actions"]):
        name, args = a["tool"], a["args"]
        if (
            name not in schemas
            or type(args) is not dict
            or set(args) != schemas[name]
            or any(type(x) is not str for x in args.values())
        ):
            raise ValueError("unexpected action")
        path = args.get("path", "")
        item = dict(tool=name, path=path)
        if i >= 12:
            reply = "Tool budget exhausted. Stop now."
        else:
            reply = ws.call(name, args)
            if name == "run_tests":
                payload = load(reply)
                if row["arm"] != "full":
                    payload.pop("failing_files", None)
                    payload.pop("failing_paths", None)
                    for field in metadata:
                        payload.pop(field, None)
                    public = unpack(dump(payload), PUBLIC, list(ws.reports))
                else:
                    public = payload
                if dump(public) != dump(ws.tests(False)):
                    raise ValueError("lost public evidence")
                item["failures"] = sum(not r["passed"] for r in public)
                item["errors"] = sorted(
                    {
                        r["actual"]["error"]
                        for r in public
                        if not r["passed"] and isinstance(r["actual"], dict)
                    }
                )
            if name == "read_file":
                invalid += path not in ws.files
                reads += path == ws.target
            if name == "write_query" and reply == "Saved":
                writes += 1
                item["sql"] = args["sql"]
                if first is None:
                    schema_first = "schema.sql" in ws.read
                    checks = ws.tests(False) + ws.tests(True)
                    first = path == ws.target and all(r["passed"] for r in checks)
                    if metadata:
                        item["first_errors"] = sorted(
                            {
                                r["actual"]["error"]
                                for r in checks
                                if not r["passed"] and isinstance(r["actual"], dict)
                            }
                        )
        if digest(reply) != a["result"]:
            raise ValueError("result digest mismatch")
        log.append(item)
    return score(
        row,
        ws,
        invalid_reads=invalid,
        target_reads=reads,
        writes=writes,
        first_correct=bool(first),
        schema_first=schema_first,
        log=log,
    )


def comparison(rows, a, b):
    result = compare(rows, a, b, pilot_source=False)
    matched = pairs(rows, a, b)
    for i, key in enumerate(("base", "candidate")):
        stats = result["all"][key]
        for field in ("first_correct", "schema_first", "target_reads", "writes"):
            stats[field] = sum(pair[i][field] for pair in matched)
    if a == "full":
        result["gate"] = result["gate"] and all(
            result[g]["candidate"]["uncached_input"] <= result[g]["base"]["uncached_input"]
            for g in ("all", "same")
        )
    else:
        result.pop("gate")
    result.pop("verdict")
    return result


def aggregate(rows, arms=ARMS, comparisons=PAIRS):
    by_arm = {}
    for arm in arms:
        group = [r for r in rows if r["arm"] == arm]
        sums = {
            k: sum(r[k] for r in group)
            for k in (
                "passed",
                "first_correct",
                "schema_first",
                "prompt_tokens",
                "cached_prompt_tokens",
                "output",
                "turns",
                "calls",
                "invalid_reads",
                "target_reads",
                "writes",
            )
        }
        sums["sessions"] = len(group)
        sums["tokens"] = sums["prompt_tokens"] + sums["output"]
        sums["uncached_input"] = sums["prompt_tokens"] - sums["cached_prompt_tokens"]
        sums["seconds"] = round(sum(r["seconds"] for r in group), 6)
        by_arm[arm] = sums
    deltas = {
        f"{b}_vs_{a}": {
            k: saving(by_arm[a][k], by_arm[b][k])
            for k in ("tokens", "seconds", "uncached_input", "turns", "calls")
        }
        for a, b in comparisons
    }
    return dict(totals=by_arm, percent_saved=deltas)


def analyze(raw):
    rows = []
    for plan, line in zip(schedule(), raw.splitlines(), strict=True):
        row = load(line.decode())
        if not plan.items() <= row.items() or row["seconds"] <= 0:
            raise ValueError("unexpected schedule or timing")
        rows.append(replay(row))
    models = {}
    for m in MODELS:
        group = [r for r in rows if r["model"] == m]
        models[m] = {f"{b}_vs_{a}": comparison(group, a, b) for a, b in PAIRS}
    return dict(sha256=sha256(raw).hexdigest(), **aggregate(rows), models=models), rows


def render(report, rows):
    tasks = {}
    for task, project in TASKS.items():
        path, issue, *_ = REPORTS[project][task]
        tasks[task] = dict(
            project=project, issue=issue, path=path, before=files(project, task)[path]
        )
    keys = "task model arm pos passed first_correct schema_first log steps seconds prompt_tokens cached_prompt_tokens output grade".split()
    payload = dict(
        tasks=tasks,
        models=report["models"],
        totals=report["totals"],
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
