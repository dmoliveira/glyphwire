"""Verify the archive, reconstruct each tool response and grade matched repairs."""

import argparse
import json
from hashlib import sha256
from itertools import product
from pathlib import Path

from glyphwire._json import dump, load

from ..agents.report import compare, score
from ..stats import pairs, saving
from .projects import TASKS
from .study import ARMS, MODELS, TOOLS, digest, schedule
from .workspace import Project, check, compile_expression, contract

OUT = Path("results/contracts")
ARCHIVE = "b8d3123cc022652cfa0970b5f19476b51cfde287fd1d236375114243feb28302"


def additional(task, text):
    try:
        fn = compile_expression(task, text)
    except (TypeError, ValueError, SyntaxError, RecursionError):
        return False
    return all(
        fn(dict(zip(task.params, v, strict=True))) == task.oracle(*v)
        for v in product((0, 1, 2, 31, 97), repeat=len(task.params))
    )


def replay(row):
    ws = Project(row["task"], row["arm"])
    schemas = {t["name"]: set(t["inputSchema"]["required"]) for t in TOOLS}
    if row["calls"] != len(row["actions"]) or row["calls"] > 16:
        raise ValueError("call count mismatch")
    log = []
    edits = []
    reads = bad_reads = offers = 0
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
                packet = load(reply)
                hint = packet.pop("declaration", None)
                if hint:
                    offers += 1
                    if hint != contract(ws.files, ws.target):
                        raise ValueError("invalid declaration")
                plain = Project(row["task"], "paths")
                plain.expr = ws.expr
                if dump(packet) != plain.call(name, args):
                    raise ValueError("test evidence changed")
                item["test"] = packet
                item["hint"] = hint
            if name == "read_file":
                bad_reads += path not in ws.files
                reads += path in ws.files and path != ws.target
            if name == "write_expression" and reply == "Saved":
                public = check(ws.task, ws.expr, False)
                hidden = check(ws.task, ws.expr, True)
                edit = dict(
                    expression=ws.expr,
                    correct=not (public or hidden),
                    valid="error" not in public,
                    extra=additional(ws.task, ws.expr),
                    error=public.get("error"),
                )
                edits.append(edit)
                item.update(edit)
        if digest(reply) != a["result"]:
            raise ValueError("result digest mismatch")
        log.append(item)
    graded = score(
        row,
        ws,
        first_correct=bool(edits and edits[0]["correct"]),
        first_invalid=bool(edits and not edits[0]["valid"]),
        dep_reads=reads,
        invalid_reads=bad_reads,
        extra_writes=max(0, ws.writes - 1),
        hints=offers,
        language=ws.task.language,
        local=ws.task.local,
        log=log,
        edits=edits,
    )
    graded.pop("sql")
    return graded


def summary(rows):
    totals = {}
    for arm in ARMS:
        group = [r for r in rows if r["arm"] == arm]
        values = {
            k: sum(r[k] for r in group)
            for k in (
                "first_correct",
                "first_invalid",
                "passed",
                "dep_reads",
                "extra_writes",
                "prompt_tokens",
                "cached_prompt_tokens",
                "output",
                "turns",
                "calls",
                "invalid_reads",
                "hints",
            )
        }
        totals[arm] = dict(
            **values,
            sessions=len(group),
            seconds=round(sum(r["seconds"] for r in group), 6),
            tokens=values["prompt_tokens"] + values["output"],
            uncached_input=values["prompt_tokens"] - values["cached_prompt_tokens"],
        )
    changes = {
        k: saving(totals["paths"][k], totals["auto"][k])
        for k in ("tokens", "uncached_input", "seconds", "turns", "calls")
    }
    return dict(totals=totals, saved=changes)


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
    return result | summary(rows)


def analyze(raw):
    rows = []
    for plan, line in zip(schedule(), raw.splitlines(), strict=True):
        row = load(line.decode())
        if not plan.items() <= row.items() or row["seconds"] <= 0:
            raise ValueError("unexpected schedule or duration")
        rows.append(replay(row))
    groups = {
        "external": [r for r in rows if not r["local"]],
        "local": [r for r in rows if r["local"]],
        "combined": rows,
    }
    results = {}
    for name, subset in groups.items():
        models = {}
        for m in MODELS:
            model = compare_model([r for r in subset if r["model"] == m])
            if name != "external":
                model.pop("gate")
            models[m] = model
        languages = {
            k: summary([r for r in subset if r["language"] == k]) for k in ("python", "typescript")
        }
        results[name] = dict(**summary(subset), models=models, languages=languages)
    verification = dict(
        edits=sum(len(r["edits"]) for r in rows),
        final_passed=sum(bool(r["edits"] and r["edits"][-1]["extra"]) for r in rows),
        disagreements=[
            [r["model"], r["task"], r["arm"], i + 1]
            for r in rows
            for i, e in enumerate(r["edits"])
            if e["extra"] != e["correct"]
        ],
    )
    return dict(sha256=sha256(raw).hexdigest(), groups=results, additional=verification), rows


def render(report, rows):
    tasks = {}
    for name, t in TASKS.items():
        path, files = t.files()
        tasks[name] = dict(
            issue=t.issue,
            language=t.language,
            path=path,
            before=files[path],
            declaration=contract(files, path),
            local=t.local,
        )
    groups = {}
    for key, g in report["groups"].items():
        groups[key] = dict(
            totals=g["totals"],
            saved=g["saved"],
            languages=g["languages"],
            models={
                m: dict(totals=v["totals"], extra=len(v["extra_turns"]), ci=v["all"]["time_ci"])
                for m, v in g["models"].items()
            },
        )
    fields = "model task arm pos passed first_correct log seconds prompt_tokens cached_prompt_tokens output turns".split()
    payload = dict(tasks=tasks, groups=groups, trials=[{k: r[k] for k in fields} for r in rows])
    return (
        Path(__file__)
        .with_name("explorer.html")
        .read_text()
        .replace("__D3__", (Path(__file__).parents[1] / "vendor/d3.min.js").read_text())
        .replace("__DATA__", dump(payload).replace("<", r"\u003c"))
    )


def read_archive(path):
    raw = path.read_bytes()
    if path.resolve() == (OUT / "trials.jsonl").resolve() and sha256(raw).hexdigest() != ARCHIVE:
        raise ValueError("archive changed")
    return analyze(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path, nargs="?", default=OUT / "trials.jsonl")
    parser.add_argument("--html", type=Path)
    args = parser.parse_args()
    report, rows = read_archive(args.archive)
    if args.html:
        args.html.write_text(render(report, rows))
    print(json.dumps(report, indent=2))
