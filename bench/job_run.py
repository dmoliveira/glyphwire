"""Collect the matched short-literal control via Codex MCP and local llama.cpp."""

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire._json import dump

from .codex_client import connected, isolated
from .finish_cases import fingerprint
from .job_replies import ARMS, TOOL, archive, cases, decide, manifest, sequence
from .local import Local
from .read_run import MODEL_HASHES


def collect(args, tasks, call, version, setup):
    if args.smoke:
        for kind in ("id", "missing", "zero_count", "positive_count", "ambiguous"):
            example = next(t for t in tasks if t.kind == kind)
            if call(example) != dump(example.result):
                raise ValueError("smoke test mismatch")
        print("MCP_READY")
        return
    client = Local()
    props = client.request("/props")
    client.client.close()
    with Path(props["model_path"]).open("rb") as fp:
        checksum = hashlib.file_digest(fp, "sha256").hexdigest()
    if props["total_slots"] != 1 or checksum != MODEL_HASHES[args.model]:
        raise ValueError("unexpected local model or server")
    meta = manifest(tasks, args.model, version, props["build_info"], args.transfer)
    dest = args.out / "environment.json"
    raw = args.out / "observations.jsonl"
    if args.resume:
        if json.loads(dest.read_text()) != meta:
            raise ValueError("different model or experimental design")
    else:
        args.out.mkdir(parents=True)
        dest.write_text(json.dumps(meta, indent=2) + "\n")
    prior = [json.loads(x) for x in raw.read_bytes().splitlines()] if raw.exists() else []
    if len(prior) >= len(tasks) * len(ARMS) * 2:
        raise ValueError("complete run or unexpected suffix")
    before = time.perf_counter_ns()
    sample = next(t for t in tasks if t.kind == "positive_count")
    for arm in ARMS:
        decide(client, sample, arm, call(sample), meta.get("selected"))
    setup.update(start=len(prior), warmup_ns=time.perf_counter_ns() - before)
    with (args.out / "sessions.jsonl").open("a") as fp:
        fp.write(dump(setup) + "\n")
    print("starting", args.model, setup, flush=True)
    with raw.open("a", buffering=1) as fp:
        for i, (t, labels) in enumerate(sequence(tasks)):
            if i < len(prior):
                if any(prior[i][k] != v for k, v in labels.items()):
                    raise ValueError("invalid prefix")
                continue
            try:
                start = time.perf_counter_ns()
                text = call(t)
                tool_ns = time.perf_counter_ns() - start
                reply, trace = decide(client, t, labels["arm"], text, meta.get("selected"))
                elapsed_ns = time.perf_counter_ns() - start
                if text != dump(t.result):
                    raise ValueError("workflow answer changed")
                obs = labels | dict(
                    tool_ns=tool_ns,
                    elapsed_ns=elapsed_ns,
                    source=fingerprint(text),
                    reply=reply,
                    trace=trace,
                )
                fp.write(dump(obs) + "\n")
                if i % 100 == 0:
                    print("saved", i + 1, flush=True)
            except (Exception, KeyboardInterrupt) as exc:
                with (args.out / "stops.jsonl").open("a") as note:
                    note.write(dump(dict(index=i, reason=type(exc).__name__)) + "\n")
                raise
    print("RECORDED_ALL", i + 1, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--model", choices=tuple(MODEL_HASHES), default="coder")
    p.add_argument("--out", type=Path)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--transfer", action="store_true")
    args = p.parse_args()
    if args.smoke and (args.out or args.resume):
        p.error("run smoke test separately")
    if not args.smoke and (
        not args.out
        or Path("runs").resolve() not in args.out.resolve().parents
        or args.out.exists() != args.resume
    ):
        p.error("choose a new directory below runs/ or use --resume for an interrupted trial")
    before = time.perf_counter_ns()
    tasks = cases(args.transfer)
    setup = {"producer_ns": time.perf_counter_ns() - before}
    with TemporaryDirectory(prefix="gw-jobs-") as tmp:
        home, project = Path(tmp).resolve() / "home", Path(tmp).resolve() / "project"
        home.mkdir()
        project.mkdir()
        env = isolated(home)
        env.update(GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0")
        Path(env["CODEX_HOME"]).mkdir()
        version = subprocess.check_output(
            ["codex", "--version"], env=env, cwd=project, text=True, timeout=90
        ).strip()
        command = [
            sys.executable,
            "-I",
            str(Path(__file__).with_name("job_server.py").resolve()),
            str(archive(args.transfer).resolve()),
        ]
        before = time.perf_counter_ns()
        with connected(project, env, {"recorded": (command, TOOL)}) as (_, invoke):
            setup["startup_ns"] = time.perf_counter_ns() - before

            def call(t):
                return invoke("recorded", TOOL, **t.tool())

            collect(args, tasks, call, version, setup)


if __name__ == "__main__":
    main()
