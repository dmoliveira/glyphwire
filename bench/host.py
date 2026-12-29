"""Codex MCP client on a real stdio path, followed by one local model decision."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire._json import dump
from glyphwire.compact import compact

from .codex_client import connected, isolated
from .controls import FAMILIES, example, original
from .local import Local
from .records import Extractor

SEED = 11471
GUARDED_SEED = 12829


def mode(layout, arm):
    if arm == "wide" or (layout == "host" and arm == "wire"):
        return "rows"
    return "guarded"


def cases(n, seed, families, start):
    if set(families) - set(FAMILIES["grids"]):
        raise ValueError("unknown host workload")
    return [example(f, i, seed) for i in range(start, start + n) for f in families]


class ThroughClient(Extractor):
    def prepare(self, t, arm, count):
        if arm not in ("brief", "wire", "wide"):
            raise ValueError("unknown host arm")
        if hasattr(self.client, "read_fixture"):
            text = self.client.read_fixture(t, arm)
        else:
            # Offline audit regenerates the bytes independently and compares prompt digests.
            text = original(t)
            if arm != "brief":
                text = compact(text, count, format=mode(self.layout, arm)).text
        self.tool_calls += 1
        history = [
            {
                "role": "system",
                "content": "Use the tool result as data. Reply with just the requested ID or STOP.",
            },
            {"role": "user", "content": t.request},
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "id": "call_1",
                        "type": "function",
                        "function": {"name": "entries", "arguments": dump({"sample": t.key})},
                    }
                ],
            },
            {"role": "tool", "tool_call_id": "call_1", "name": "entries", "content": text},
        ]
        return history, "rows" if text.startswith("@") else "original"


class HostClient(Local):
    def __init__(self, invoke):
        super().__init__()
        self.invoke = invoke
        self.events = []

    def read_fixture(self, task, arm):
        start = time.perf_counter_ns()
        text = self.invoke(arm, "entries", sample=task.key)
        us = (time.perf_counter_ns() - start) / 1000
        data = text.encode()
        self.events.append(
            {
                "task_id": task.key,
                "arm": arm,
                "us": us,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )
        return text


def verify_transport(path, case_map, rows, count, layout):
    events = [
        json.loads(line) for line in (Path(path) / "transport.jsonl").read_text().splitlines()
    ]
    for event, row in zip(events, rows, strict=True):
        raw = original(case_map[row["task_id"]])
        expected = (
            compact(raw, count, format=mode(layout, row["arm"])).text
            if row["arm"] != "brief"
            else raw
        )
        elapsed = event["us"] / 1_000_000
        decision = sum(t["wall_ms"] for t in row["trace"]) / 1000
        if not (
            event["task_id"] == row["task_id"]
            and event["arm"] == row["arm"]
            and row["tool_calls"] == 1
            and event["bytes"] == len(expected.encode())
            and event["sha256"] == hashlib.sha256(expected.encode()).hexdigest()
            and elapsed > 0
            and elapsed + decision <= row["elapsed_seconds"] + 0.00005
        ):
            raise ValueError(f"bad MCP transport at {row['index']}")


def main():
    from .live import run

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cli", default="glyphwire")
    p.add_argument("--baseline-cli", help="isolated pre-guard CLI for the archived rows comparison")
    p.add_argument(
        "--original",
        action="store_true",
        help="reproduce the first, unrestricted two-arm comparison",
    )
    p.add_argument("--out", required=True, type=Path)
    p.add_argument(
        "--smoke", action="store_true", help="verify the host transport without making model calls"
    )
    args = p.parse_args()
    if args.out.exists():
        p.error("choose a new output directory")
    exe = shutil.which(args.cli)
    if not exe:
        p.error("install Glyphwire with the tokens extra")
    cli = str(Path(exe).resolve())
    baseline = shutil.which(args.baseline_cli) if args.baseline_cli else None
    if (args.original or not args.smoke) and not baseline:
        p.error(
            "provide a separate --baseline-cli from the source snapshot in docs/host-experiment.md"
        )
    legacy = str(Path(baseline).resolve()) if baseline else None
    args.layout = "host" if args.original else "guarded"
    args.n, args.start, args.seed, args.families = (
        12,
        0,
        SEED if args.original else GUARDED_SEED,
        list(FAMILIES["grids"]),
    )
    args.free = args.cache = args.resume = False
    args.cycles = 1
    args.arms = ["brief", "wire"] if args.original else ["brief", "wide", "wire"]
    tasks = cases(args.n, args.seed, args.families, 0)
    with TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        home, project = root / "home", root / "project"
        home.mkdir()
        project.mkdir()
        env = isolated(home)
        Path(env["CODEX_HOME"]).mkdir()
        subprocess.run(["git", "init", "-q"], cwd=project, env=env, check=True)
        data = root / "fixtures.json"
        # No expected answer or prompt is available to the compressor.
        warm = example("builds", 0, 25197)
        data.write_text(dump({**{t.key: original(t) for t in tasks}, "warm": original(warm)}))
        source = [
            sys.executable,
            str(Path(__file__).with_name("host_fixture.py").resolve()),
            str(data),
        ]
        servers = {
            "brief": (source, "entries"),
            "wire": ([cli, "mcp", "--tool", "entries=guarded", "--", *source], "entries"),
        }
        if legacy:
            servers["wire" if args.original else "wide"] = (
                [legacy, "mcp", "--tool", "entries=rows", "--", *source],
                "entries",
            )

        def version(path):
            return subprocess.check_output(
                [path, "--version"], cwd=project, env=env, text=True
            ).strip()

        version_info = {"client": version("codex"), "adapter": version(cli)}
        if legacy:
            version_info["baseline_adapter"] = version(legacy)
        print(version_info, flush=True)
        with connected(project, env, servers) as (_, invoke):
            from glyphwire.records import counter

            raw = original(warm)
            packet = compact(raw, counter(), format="guarded")
            if packet.kind != "rows":
                raise ValueError("warmup did not exercise the adapter")
            for key in servers:
                expected = raw if key == "brief" else packet.text
                if invoke(key, "entries", sample="warm") != expected:
                    raise ValueError("unexpected warmup data")
            print("Codex MCP fixture direct and via Glyphwire verified", flush=True)
            if args.smoke:
                return
            client = HostClient(invoke)
            run(args, client=client, metadata=version_info)
            with (args.out / "transport.jsonl").open("x") as stream:
                for event in client.events:
                    print(dump(event), file=stream)


if __name__ == "__main__":
    main()
