"""Repeat the exact-name integration check on a reviewed, immutable Git snapshot."""

import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire import counter
from glyphwire._json import dump
from glyphwire.symbols import snapshot

from .codex_client import connected, isolated
from .git_tool import REV, SCOPES, SOURCE, serialize
from .stats import percentile
from .symbols import QUESTIONS, SEED, cases, indexes

ENCODINGS = ("o200k_base", "cl100k_base")


def workload():
    tests = []
    for t in cases(12, SEED, list(QUESTIONS), 0):
        if "`" not in t.request:
            continue
        literal = t.request.split("`")[1]
        tests.append({"task": t.key, "scope": t.family, "name": literal})
    tests.extend({"task": f"duplicate-{i}", "scope": "adapters", "name": "run"} for i in (1, 2))
    if len(tests) != 38:
        raise ValueError("wrong test inventory")
    return tests


def expected(q, data):
    matches = [r for r in data[q["scope"]] if r["name"] == q["name"]]
    if len(matches) > 1:
        answer = {"status": "ambiguous", "matches": len(matches)}
    elif matches:
        row = matches[0]
        answer = {"status": "found", "path": row["path"], "line": row["line"], "kind": row["kind"]}
    else:
        answer = {"status": "missing"}
    return answer, serialize(matches, True) or "missing"


def stdio(project, env, servers, queries):
    start = time.perf_counter_ns()
    with connected(project, env, servers) as (_, invoke):
        setup_us = (time.perf_counter_ns() - start) // 1000
        values = []
        for q in queries:
            start = time.perf_counter_ns()
            raw = invoke(q["scope"], "find_symbol", name=q["name"])
            values.append({"us": (time.perf_counter_ns() - start) // 1000, "raw": raw})
        try:
            invoke("adapters", "find_symbol", name="Bridge", path="../elsewhere.py")
        except RuntimeError as err:
            if not any(
                s in str(err) for s in ("exact Python identifier", "-32602", "fixture call failed")
            ):
                raise
        else:
            raise ValueError("accepted an unexpected path parameter")
        if invoke("adapters", "find_symbol", name="run") != values[-1]["raw"]:
            raise ValueError("server unavailable after rejected call")
    return {"setup_us": setup_us, "values": values, "rejected_path": True}


def run(cli):
    queries = workload()
    with TemporaryDirectory(prefix="gw-symbols-") as tmp:
        root = Path(tmp).resolve()
        home, project = root / "home", root / "sample project"
        project.mkdir()
        home.mkdir()
        env = isolated(home)
        subprocess.run(["git", "init", "-q"], cwd=project, env=env, check=True)

        def run(*cmd):
            return subprocess.check_output(cmd, cwd=project, env=env, text=True, timeout=90)

        specs = {}
        tables = indexes()
        checked = 0
        for scope in QUESTIONS:
            files = SCOPES[scope]
            for path in files:
                dest = project / path
                dest.parent.mkdir(exist_ok=True, parents=True)
                dest.write_bytes(
                    subprocess.check_output(
                        ["git", "-C", str(SOURCE), "show", REV + ":" + path], env=env, timeout=30
                    )
                )
            actual = snapshot(project, files)
            locations = sorted(
                (path, line, kind, name)
                for name, rows in actual.items()
                for path, line, kind in rows
            )
            if locations != sorted(
                (r["path"], r["line"], r["kind"], r["name"]) for r in tables[scope]
            ):
                raise ValueError(f"AST and Git disagree on {scope}")
            checked += len(locations)
            config = run(cli, "config", "--host", "generic", "--name", scope, "--symbols", *files)
            specs[scope] = json.loads(config)["mcpServers"][scope]
        programs = {k: ([v["command"], *v["args"]], "find_symbol") for k, v in specs.items()}
        native = stdio(project, env, programs, queries)
        print("Codex returned all 38 results and rejected path injection", flush=True)
        js = SOURCE / "scripts/check-symbol-sdk.cjs"
        sdk = json.loads(
            subprocess.check_output(
                ["node", str(js)],
                text=True,
                cwd=project,
                env={**env, "NODE_PATH": os.environ.get("NODE_PATH", "")},
                input=dump({"specs": specs, "queries": queries}),
                timeout=240,
            )
        )
        print("TypeScript SDK returned all 38 results and rejected extra arguments", flush=True)
        return {
            "revision": REV,
            "queries": queries,
            "verified_locations": checked,
            "version": run(cli, "--version").strip(),
            "client": run("codex", "--version").strip(),
            "clients": {"codex": native, "sdk": sdk},
        }


def verify(data):
    queries = workload()
    if (
        data["queries"] != queries
        or data["revision"] != REV
        or set(data["clients"]) != {"codex", "sdk"}
    ):
        raise ValueError("source or query mismatch")
    tables = indexes()
    if data["verified_locations"] != sum(len(tables[scope]) for scope in QUESTIONS):
        raise ValueError("incomplete Git validation")
    enc = {key: counter(key) for key in ENCODINGS}
    totals = {key: {mode: 0 for mode in ("json", "text", "filtered", "tool")} for key in enc}
    times = {}
    for name, client in data["clients"].items():
        if not client["rejected_path"] or not client["setup_us"] > 0:
            raise ValueError("boundary or startup error")
        elapsed = []
        for q, obs in zip(queries, client["values"], strict=True):
            answer, control = expected(q, tables)
            rows = tables[q["scope"]]
            if dump(answer) != obs["raw"] or not obs["us"] > 0:
                raise ValueError(f"unexpected result {q['task']}")
            elapsed.append(obs["us"])
            if name == "codex" and not q["task"].startswith("duplicate-"):
                for key, count in enc.items():
                    for label, text in (
                        ("json", serialize(rows)),
                        ("text", serialize(rows, True)),
                        ("filtered", control),
                        ("tool", obs["raw"]),
                    ):
                        totals[key][label] += count(text)
        times[name] = {
            "setup_us": client["setup_us"],
            "count": len(elapsed),
            "p50_us": percentile(elapsed, 0.5),
            "p95_us": percentile(elapsed, 0.95),
            "p99_us": percentile(elapsed, 0.99),
        }
    return {"tokens_on_36_requests": totals, "timing_all_requests": times}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cli", default="glyphwire")
    p.add_argument("--out", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    if args.check:
        data = json.loads((SOURCE / "results/symbol-tool.json").read_text())
        summary = verify(data)
        if data["summary"] != summary:
            p.error("summary mismatch")
    else:
        cli = shutil.which(args.cli)
        if not cli or not args.out or args.out.exists():
            p.error("use the installed CLI and a new --out filename")
        data = run(str(Path(cli).resolve()))
        data["summary"] = summary = verify(data)
        args.out.parent.mkdir(exist_ok=True, parents=True)
        with args.out.open("x") as stream:
            json.dump(data, stream, indent=2)
            print(file=stream)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
