"""Collect a deterministic Git fixture and measure the local Codex MCP round trips."""

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from bench.codex_client import connected, isolated
from glyphwire._json import dump

from .codec import WIDTH, decode
from .server import MODES, TOOL

TIP = "17248fdb33bc81a1ee20063d6f486ce6dc1a2e2b"
KINDS = ("inventory", "review", "activity")
ARMS = ("one", *MODES)
WINDOWS = 15
OUT = Path("results/windows")
NAME = "observations.jsonl"


def collect(repo=Path("."), tip=TIP, windows=WINDOWS):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=repo).decode()

    refs = git("rev-list", "--first-parent", f"-{windows * WIDTH + 1}", tip).splitlines()[::-1]
    if len(refs) != windows * WIDTH + 1:
        raise ValueError("full Git history required")

    def names(*args):
        data = git(*args)
        return sorted(data[:-1].split("\0")) if data else []

    def changes(base, tip):
        return names(
            "diff-tree", "--no-commit-id", "--no-renames", "-r", "--name-only", "-z", base, tip
        )

    tasks = []
    for i in range(0, windows * WIDTH, WIDTH):
        base, *tips = refs[i : i + WIDTH + 1]
        tasks.extend(
            [
                [names("ls-tree", "-r", "--name-only", "-z", tip) for tip in tips],
                [changes(base, tip) for tip in tips],
                [changes(tip + "^1", tip) for tip in tips],
            ]
        )
    return tasks


def schedule():
    rng = Random(92217)
    order = list(range(WINDOWS * len(KINDS)))
    rng.shuffle(order)
    modes = {i: rng.sample(ARMS, len(ARMS)) for i in order}
    for rep, keys in enumerate((order, order[::-1])):
        for key in keys:
            for pos, arm in enumerate(modes[key] if not rep else modes[key][::-1]):
                yield dict(key=key, rep=rep, pos=pos, arm=arm)


def reads(arm, key):
    if arm == "fixed":
        return ["plain" if KINDS[key % len(KINDS)] == "activity" else "bitmap"]
    return range(WIDTH) if arm == "one" else [arm]


def digest(replies):
    return hashlib.sha256(dump(replies).encode()).hexdigest()


def measure(invoke, key, arm, expected):
    replies, decoded = [], []
    start = perf_counter_ns()
    for mode in reads(arm, key):
        reply = invoke("gw", TOOL, key=key, read=mode)
        replies.append(reply)
        decoded.extend(decode(reply, key, mode if arm == "one" else None))
    elapsed = perf_counter_ns() - start
    if decoded != expected:
        raise ValueError("received history differs from source")
    return dict(ns=elapsed, sha256=digest(replies))


def run(path, tasks, sequence=schedule, arms=ARMS):
    with TemporaryDirectory(prefix="glyphwire-history-") as tmp:
        root = Path(tmp).resolve()
        home, project = root / "home", root / "project"
        home.mkdir()
        project.mkdir()
        env = isolated(home)
        Path(env["CODEX_HOME"]).mkdir()
        data = root / "tasks.jsonl"
        data.write_text("".join(dump(rows) + "\n" for rows in tasks))
        command = [
            sys.executable,
            "-B",
            str(Path(__file__).with_name("server.py").resolve()),
            str(data),
        ]
        version = subprocess.check_output(
            ["codex", "--version"], cwd=project, env=env, text=True
        ).strip()
        print(version, digest(tasks), flush=True)
        with connected(project, env, {"gw": (command, TOOL)}) as (_, invoke):
            for arm in arms:
                measure(invoke, 0, arm, tasks[0])
            with path.open("x", buffering=1) as out:
                for n, trial in enumerate(sequence(), 1):
                    key = trial["key"]
                    row = trial | measure(invoke, key, trial["arm"], tasks[key])
                    out.write(dump(row) + "\n")
                    if n % 40 == 0:
                        print(n, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    run(args.directory / NAME, collect())
