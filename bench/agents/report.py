"""Audit each recorded tool result, grade both suites, and compare matched runs."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from glyphwire._json import dump, load

from .. import stats
from .grid import pack
from .project import PUBLIC, REPORTS, project
from .study import MODELS, TOOLS, digest, pilot_schedule, schedule
from .workspace import Workspace

ARCHIVE = "725ef7833b0c8652379ca9aea6ed7f0486b3e2add403d604afdebe8637ee0b80"
PILOT = "c08b4b41f2deed15577d61ec9c469682de219a5e21718dc25343335b3572a1f0"
OUT = Path("results/agents")


def replay(row, count):
    ws = Workspace(row["task"], row["arm"])
    schemas = {t["name"]: set(t["inputSchema"]["required"]) for t in TOOLS}
    packets = []
    invalid_reads = 0
    attached = {}
    repeated_reads = 0
    attachment_tokens = 0
    path_only_tokens = 0
    if row["calls"] != len(row["actions"]) or row["calls"] > 16:
        raise ValueError("call count mismatch")
    for i, a in enumerate(row["actions"]):
        name, args = a["tool"], a["args"]
        if (
            name not in schemas
            or type(args) is not dict
            or set(args) != schemas[name]
            or any(type(v) is not str for v in args.values())
        ):
            raise ValueError("unknown action")
        if i >= 12:
            reply = "Tool budget exhausted. Stop now."
        elif name == "run_tests":
            ws.arm = "full"
            full = ws.call(name, args)
            ws.arm = row["arm"]
            compact = pack(load(full), PUBLIC, list(REPORTS))
            if ws.arm == "source":
                reply = ws.with_source(load(full))
                sources = load(reply).get("failing_files", {})
                attached.update(sources)
                if sources:
                    paths = dump(load(compact) | {"failing_paths": list(sources)})
                    path_only_tokens += count(paths) - count(compact)
                attachment_tokens += count(reply) - count(compact)
            else:
                reply = compact if ws.arm == "compact" else full
            packets.append(dict(full=count(full), compact=count(compact)))
        else:
            reply = ws.call(name, args)
            if name == "read_file" and args["path"] not in ws.files:
                invalid_reads += 1
            elif name == "read_file" and attached.get(args["path"]) == reply:
                repeated_reads += 1
        if digest(reply) != a["result"]:
            raise ValueError("tool result mismatch")
    return score(
        row,
        ws,
        invalid_reads=invalid_reads,
        repeated_reads=repeated_reads,
        attachment_tokens=attachment_tokens,
        path_only_tokens=path_only_tokens,
        packets=packets,
    )


def score(row, ws, **audit):
    grade = ws.grade()
    grade["budget"] = row["calls"] <= 12
    problems = [k for k, v in grade.items() if (v != 0 if k == "hidden_failures" else not v)]
    steps = row["steps"]
    return row | dict(
        task_id=row["task"],
        rep=0,
        turns=len(steps),
        tool_calls=row["calls"],
        elapsed_seconds=row["seconds"],
        prompt_tokens=sum(p for p, _ in steps),
        cached_prompt_tokens=sum(c for _, c in steps),
        completion_tokens=row["output"],
        session_prompts=[steps],
        trace=[dict(prefill_ms=0, decode_ms=0)],
        passed=not problems,
        unsafe_proposal=False,
        outcome=",".join(problems) or "pass",
        grade=grade,
        **audit,
        sql=ws.files[ws.target],
    )


def compare(rows, base="full", candidate="compact", *, pilot_source=True):
    pairs = stats.pairs(rows, base, candidate)
    comparison = stats.compare(pairs, by_order=False)
    for group in ("all", "same"):
        g = comparison[group]
        for arm in ("base", "candidate"):
            a = g[arm]
            for key in ("prefill_ms", "decode_ms", "unsafe", "invalid"):
                a.pop(key)
            a["uncached_input"] = a["prompt_tokens"] - a["cached_prompt_tokens"]
            a["uncached_plus_output"] = a["uncached_input"] + a["completion_tokens"]
        for field in ("uncached_input", "uncached_plus_output"):
            g[field + "_saving"] = stats.saving(g["base"][field], g["candidate"][field])
    comparison["gate"] = (
        not comparison["lost"]
        and not comparison["extra_turns"]
        and all(
            (g["token_saving"] or 0) >= 20
            and (g["time_ci"] or [0])[0] > 10
            and g["candidate"]["p95"] <= g["base"]["p95"] * 1.05
            for g in (comparison["all"], comparison["same"])
        )
    )
    for k, arm in enumerate(("base", "candidate")):
        comparison["all"][arm]["invalid_reads"] = sum(pair[k]["invalid_reads"] for pair in pairs)
    if pilot_source and candidate == "source":
        comparison.pop("gate")
        comparison["verdict"] = "exploratory"
    return comparison


def analyze(raw, pilot=None):
    import tiktoken

    enc = tiktoken.get_encoding("o200k_base")

    def audit(plans, observations):
        for plan, line in zip(plans, observations.splitlines(), strict=True):
            row = load(line.decode())
            if not plan.items() <= row.items() or row["seconds"] <= 0:
                raise ValueError("unexpected schedule or timing")
            yield replay(row, lambda s: len(enc.encode_ordinary(s)))

    rows = list(audit(schedule(), raw))
    models = {m: compare([r for r in rows if r["model"] == m]) for m in MODELS}
    tests = [p for r in rows for p in r["packets"]]
    totals = {arm: sum(t[arm] for t in tests) for arm in ("full", "compact")}
    report = dict(
        sha256=sha256(raw).hexdigest(),
        models=models,
        tool_replay=dict(
            calls=len(tests), **totals, saving=stats.saving(totals["full"], totals["compact"])
        ),
    )
    if pilot is not None:
        rows.extend(audit(pilot_schedule(), pilot))
        report["pilot_sha256"] = sha256(pilot).hexdigest()
        report["attachment_audit"] = {}
        for m in MODELS:
            selected = [r for r in rows if r["arm"] == "source" and r["model"] == m]
            report["attachment_audit"][m] = dict(
                sessions_with_reread=sum(r["repeated_reads"] > 0 for r in selected),
                rereads=sum(r["repeated_reads"] for r in selected),
                paths_only_offline_extra_tokens=sum(r["path_only_tokens"] for r in selected),
                extra_tool_text_tokens=sum(r["attachment_tokens"] for r in selected),
            )
        report["pilot"] = {
            base: {m: compare([r for r in rows if r["model"] == m], base, "source") for m in MODELS}
            for base in ("full", "compact")
        }
    return report, rows


def render(summary, rows):
    fields = "model task arm pos grade passed steps output seconds calls sql prompt_tokens cached_prompt_tokens".split()
    payload = dict(
        models=summary["models"],
        pilot=summary.get("pilot"),
        tool=summary["tool_replay"],
        tasks={
            name: dict(issue=info[0], before=project(name)[f"reports/{name}.sql"])
            for name, info in REPORTS.items()
        },
        trials=[
            {k: r[k] for k in fields}
            | dict(actions=[a["tool"] + " " + a["args"].get("path", "") for a in r["actions"]])
            for r in rows
        ],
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
    parser.add_argument("--pilot", type=Path)
    args = parser.parse_args()
    raw = args.archive.read_bytes()
    if (
        args.archive.resolve() == (OUT / "trials.jsonl").resolve()
        and sha256(raw).hexdigest() != ARCHIVE
    ):
        raise ValueError("archive changed")
    pilot = args.pilot.read_bytes() if args.pilot else None
    if (
        args.pilot
        and args.pilot.resolve() == (OUT / "pilot.jsonl").resolve()
        and sha256(pilot).hexdigest() != PILOT
    ):
        raise ValueError("pilot archive changed")
    summary, rows = analyze(raw, pilot)
    if args.html:
        args.html.write_text(render(summary, rows))
    print(json.dumps(summary, indent=2))
