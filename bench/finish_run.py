"""Collect synthetic last-reply observations via a real Codex client and local llama.cpp."""

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire._json import dump

from . import echo_cases, finish_cases
from .codex_client import connected, isolated
from .controls import example
from .finish_cases import decide, fingerprint, truth
from .host import arguments
from .local import Local
from .read_paired_run import packet, produce
from .read_run import MODEL_HASHES


def run(out, smoke, resume, model, design=finish_cases):
    if not smoke:
        if (
            not out.resolve().is_relative_to(Path("runs").resolve())
            or out.resolve() == Path("runs").resolve()
        ):
            raise ValueError("choose a child of runs/")
        if resume != out.exists():
            raise ValueError("choose a new location or resume an existing trial")
    groups = design.cohorts()
    warm = example("delivery", 0, 5081447)
    cases = [warm, *[t for batch in groups.values() for t in batch]]
    start = time.perf_counter_ns()
    data = {t.key: produce(t) for t in cases}
    if len(data) != len(cases):
        raise ValueError("duplicate job keys")
    producer = time.perf_counter_ns() - start
    with TemporaryDirectory(prefix="gw-display-") as tmp:
        root = Path(tmp).resolve()
        home, project = root / "home", root / "project"
        home.mkdir()
        project.mkdir()
        env = isolated(home)
        env.update(GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0")
        Path(env["CODEX_HOME"]).mkdir()
        (root / "checked.json").write_text(dump(data))
        command = [
            sys.executable,
            "-I",
            str(Path(__file__).with_name("read_fixture.py").resolve()),
            str(root / "checked.json"),
        ]
        version = subprocess.check_output(
            ["codex", "--version"], env=env, cwd=project, text=True, timeout=90
        ).strip()
        before = time.perf_counter_ns()
        with connected(project, env, {"checked": (command, "entries")}) as (_, invoke):
            startup = time.perf_counter_ns() - before

            def call(t):
                return invoke("checked", "entries", **arguments(t, "lookclient"))

            if call(warm) != packet(warm, "verified"):
                raise ValueError("warm-up tool error")
            print(version, "tool ready", flush=True)
            if smoke:
                for t in (groups["regression"][144], groups["new"][0]):
                    if decide(None, t, "direct", call(t)) != (truth(t), []):
                        raise ValueError("MCP mismatch")
                print("MCP_READY")
                return
            client = Local()
            info = client.request("/props")
            client.client.close()
            with Path(info["model_path"]).open("rb") as handle:
                checksum = hashlib.file_digest(handle, "sha256").hexdigest()
            if info["total_slots"] != 1 or checksum != MODEL_HASHES[model]:
                raise ValueError("unexpected local model")
            meta = design.manifest(groups) | dict(
                client=version, model=model, model_sha256=checksum, build=info["build_info"]
            )
            out.mkdir(parents=True, exist_ok=True)
            meta_file = out / "environment.json"
            raw = out / "observations.jsonl"
            if resume:
                if json.loads(meta_file.read_text()) != meta:
                    raise ValueError("cannot resume across different environments")
            else:
                meta_file.write_text(json.dumps(meta, indent=2) + "\n")
            prior = (
                [json.loads(line) for line in raw.read_text().splitlines()] if raw.is_file() else []
            )
            before = time.perf_counter_ns()
            for arm in design.ARMS:
                decide(client, warm, arm, call(warm))
            setup = dict(
                start=len(prior),
                producer_ns=producer,
                startup_ns=startup,
                warmup_ns=time.perf_counter_ns() - before,
            )
            with (out / "sessions.jsonl").open("a") as handle:
                handle.write(dump(setup) + "\n")
            print("starting", model, setup, flush=True)
            with raw.open("a", buffering=1) as handle:
                for index, (t, identity) in enumerate(design.sequence(groups)):
                    if index < len(prior):
                        if any(prior[index][k] != v for k, v in identity.items()):
                            raise ValueError("invalid prefix")
                        continue
                    try:
                        start = time.perf_counter_ns()
                        text = call(t)
                        tool_ns = time.perf_counter_ns() - start
                        reply, trace = decide(client, t, identity["arm"], text)
                        elapsed_ns = time.perf_counter_ns() - start
                        if text != packet(t, "verified"):
                            raise ValueError("unexpected tool bytes")
                        row = identity | dict(
                            tool_ns=tool_ns,
                            elapsed_ns=elapsed_ns,
                            source=fingerprint(text),
                            reply=reply,
                            trace=trace,
                        )
                        handle.write(dump(row) + "\n")
                        if index % 100 == 0:
                            print("recorded", index + 1, identity["group"], flush=True)
                    except Exception as exc:
                        with (out / "stops.jsonl").open("a") as fh:
                            fh.write(dump({"index": index, "reason": type(exc).__name__}) + "\n")
                        raise
            print("RECORDED_ALL", index + 1, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--echo", action="store_true", help="run the follow-up letter study")
    parser.add_argument("--model", choices=sorted(MODEL_HASHES), default="coder")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if not args.smoke and not args.out:
        parser.error("need --out for collection")
    run(args.out, args.smoke, args.resume, args.model, echo_cases if args.echo else finish_cases)


if __name__ == "__main__":
    main()
