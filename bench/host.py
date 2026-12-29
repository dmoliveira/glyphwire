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
from glyphwire.lookup import checked_table

from . import symbols
from .codex_client import connected, isolated
from .controls import FAMILIES, example, original
from .local import Local
from .records import Extractor

SEED = 11471
GUARDED_SEED = 12829
SEEDS = {
    "host": SEED,
    "guarded": GUARDED_SEED,
    "logclient": 13907,
    "lookclient": 15053,
    "symbols": symbols.SEED,
}


def arguments(t, layout):
    # Reproduce the exact predicate stated in the request. Never inspect an expected answer.
    if layout == "symbols":
        return {"scope": t.family}
    args = {"sample": t.key}
    if layout == "lookclient":
        args["where"] = {
            "builds": {"outcome": "failed"},
            "delivery": {"stage": "rollback"},
            "staff": {
                "office": t.request.removeprefix("Which team ID has its office in ").split("?")[0]
            },
            "metrics": {"status_code": 429},
        }[t.family]
    return args


def packet(t, layout, arm, count):
    if layout == "symbols":
        return symbols.packet(t, arm, count)
    text = original(t)
    if arm == "brief":
        return text
    if layout == "lookclient" and arm == "wire":
        return checked_table(text, arguments(t, layout)["where"], count).text
    return compact(text, count, format=mode(layout, arm)).text


def mode(layout, arm):
    if arm == "wide" or (layout == "host" and arm == "wire"):
        return "rows"
    return {"guarded": "guarded", "logclient": "labels", "lookclient": "lookup"}[layout]


def cases(n, seed, families, start):
    if set(families) - set(FAMILIES["grids"]) - set(FAMILIES["journal"]):
        raise ValueError("unknown host workload")
    return [example(f, i, seed) for i in range(start, start + n) for f in families]


class ThroughClient(Extractor):
    def prepare(self, t, arm, count):
        if arm not in ("brief", "wire", "wide", "text"):
            raise ValueError("unknown host arm")
        if hasattr(self.client, "read_fixture"):
            text = self.client.read_fixture(t, arm, self.layout)
        else:
            # Offline audit regenerates the bytes independently and compares prompt digests.
            text = packet(t, self.layout, arm, count)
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
                        "function": {
                            "name": "entries",
                            "arguments": dump(arguments(t, self.layout)),
                        },
                    }
                ],
            },
            {"role": "tool", "tool_call_id": "call_1", "name": "entries", "content": text},
        ]
        kind = "original"
        if self.layout == "symbols":
            kind = {"brief": "original", "text": "text", "wire": "tree"}[arm]
        elif text.startswith("@"):
            kind = "labels" if self.layout == "logclient" else "rows"
        elif self.layout == "logclient" and text.startswith("{"):
            kind = "runs"
        return history, kind


class HostClient(Local):
    def __init__(self, invoke):
        super().__init__()
        self.invoke = invoke
        self.events = []

    def read_fixture(self, task, arm, layout):
        start = time.perf_counter_ns()
        text = self.invoke(arm, "entries", **arguments(task, layout))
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
    packets = json.loads((Path(path) / "packets.json").read_text(encoding="utf-8"))
    for event, row in zip(events, rows, strict=True):
        expected = packet(case_map[row["task_id"]], layout, row["arm"], count)
        elapsed = event["us"] / 1_000_000
        decision = sum(t["wall_ms"] for t in row["trace"]) / 1000
        if not (
            event["task_id"] == row["task_id"]
            and event["arm"] == row["arm"]
            and packets[row["task_id"]][row["arm"]] == expected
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
    p.add_argument("--layout", choices=list(SEEDS), default="lookclient")
    p.add_argument("--out", type=Path, help="new directory for a scored run")
    p.add_argument(
        "--smoke", action="store_true", help="verify the host transport without making model calls"
    )
    args = p.parse_args()
    if not args.smoke and args.out is None:
        p.error("supply --out for a scored run")
    if args.out and args.out.exists():
        p.error("choose a new output directory")
    exe = shutil.which(args.cli)
    if not exe:
        p.error("install Glyphwire with the tokens extra")
    cli = str(Path(exe).resolve())
    baseline = shutil.which(args.baseline_cli) if args.baseline_cli else None
    if args.layout in ("host", "guarded", "lookclient") and not args.smoke and not baseline:
        p.error(
            "provide a separate --baseline-cli from the source snapshot in docs/host-experiment.md"
        )
    legacy = str(Path(baseline).resolve()) if baseline else None
    args.n, args.start, args.seed = 12, 0, SEEDS[args.layout]
    args.families = list(FAMILIES["journal" if args.layout == "logclient" else "grids"])
    args.free = args.cache = args.resume = False
    args.cycles = 1
    args.arms = (
        ["brief", "wire"] if args.layout in ("host", "logclient") else ["brief", "wide", "wire"]
    )
    if args.layout == "symbols":
        args.families = list(symbols.QUESTIONS)
        args.arms = ["brief", "text", "wire"]
        tasks = symbols.cases(args.n, args.seed, args.families, 0)
        if legacy:
            p.error("the Git trial does not use an archived adapter")
    else:
        tasks = cases(args.n, args.seed, args.families, 0)
    with TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        home, project = root / "home", root / "project"
        home.mkdir()
        project.mkdir()
        env = isolated(home)
        Path(env["CODEX_HOME"]).mkdir()
        subprocess.run(["git", "init", "-q"], cwd=project, env=env, check=True)
        if args.layout == "symbols":
            warm = symbols.warmup()
            warm_args = arguments(warm, args.layout)
            script = str(Path(__file__).with_name("git_tool.py").resolve())
            source = [sys.executable, script, "json"]
            servers = {
                "brief": (source, "entries"),
                "wire": ([cli, "mcp", "--tool", "entries=json", "--", *source], "entries"),
                "text": ([sys.executable, script, "text"], "entries"),
            }
        else:
            data = root / "fixtures.json"
            # No expected answer or prompt is available to the compressor.
            warm = example(args.families[0], 0, 25197)
            data.write_text(dump({**{t.key: original(t) for t in tasks}, "warm": original(warm)}))
            source = [
                sys.executable,
                str(Path(__file__).with_name("host_fixture.py").resolve()),
                str(data),
            ]
            policy = mode(args.layout, "wire")
            servers = {
                "brief": (source, "entries"),
                "wire": ([cli, "mcp", "--tool", f"entries={policy}", "--", *source], "entries"),
            }
            if args.layout in ("host", "guarded") and not legacy:
                p.error("use a reference --baseline-cli for the archived adapter")
            if legacy and args.layout != "logclient":
                servers["wire" if args.layout == "host" else "wide"] = (
                    [legacy, "mcp", "--tool", "entries=rows", "--", *source],
                    "entries",
                )

            warm_args = {**arguments(warm, args.layout), "sample": "warm"}

        def version(path):
            return subprocess.check_output(
                [path, "--version"], cwd=project, env=env, text=True
            ).strip()

        version_info = {"client": version("codex"), "adapter": version(cli)}
        if legacy and args.layout != "logclient":
            version_info["baseline_adapter"] = version(legacy)
        print(version_info, flush=True)
        with connected(project, env, servers) as (_, invoke):
            from glyphwire.records import counter

            plain = packet(warm, args.layout, "brief", counter())
            for key in servers:
                expected = packet(warm, args.layout, key, counter())
                if key == "wire" and expected == plain:
                    raise ValueError("warmup did not exercise the adapter")
                until = time.monotonic() + 60
                while True:
                    actual = invoke(key, "entries", **warm_args)
                    if actual == expected:
                        break
                    if actual != plain or time.monotonic() >= until:
                        raise ValueError("unexpected warmup data, check the tokenizer installation")
                    # Only the separate warmup sample may be repeated. Scored
                    # requests always count, including any slow or unmodified reply.
                    time.sleep(0.5)
            print("Codex MCP fixture direct and via Glyphwire verified", flush=True)
            if args.smoke:
                return
            client = HostClient(invoke)
            run(args, client=client, metadata=version_info)
            packets = {
                task.key: {arm: packet(task, args.layout, arm, counter()) for arm in args.arms}
                for task in tasks
            }
            (args.out / "packets.json").write_text(
                json.dumps(packets, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            with (args.out / "transport.jsonl").open("x") as stream:
                for event in client.events:
                    print(dump(event), file=stream)


if __name__ == "__main__":
    main()
