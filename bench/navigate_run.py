"""Run the native CLI with the installed symbol tool and three direct index controls."""

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .codex_client import isolated
from .delivery import dumps, require
from .git_tool import REV, SCOPES, SOURCE
from .live import stamp
from .native import digest
from .native_run import environment, launch, observe
from .native_score import grade
from .navigate import ARMS, SEED, Search, cases, schedule
from .symbols import check_source


def prepare(root):
    """Use the same committed sources for every arm. Never import target code."""
    check_source()
    documents = {}
    env = isolated(root)
    for paths in SCOPES.values():
        for name in paths:
            docs = subprocess.check_output(
                ["git", "-C", str(SOURCE), "show", REV + ":" + name], env=env, timeout=30
            )
            documents[name] = docs
    return documents


class Fixture:
    def __init__(self, documents):
        self.documents = documents

    def write(self, project, task):
        for name in SCOPES[task.scope]:
            dst = project / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(self.documents[name])

    def __call__(self, cli, env, project, task, arm):
        self.write(project, task)
        if arm == "installed":
            cfg = json.loads(
                subprocess.check_output(
                    [cli, "config", "--host", "claude", "--symbols", *SCOPES[task.scope]],
                    cwd=project,
                    env=env,
                    text=True,
                    timeout=30,
                    stdin=subprocess.DEVNULL,
                )
            )
        else:
            fixture = project.parent / "inventory.json"
            fixture.write_text(dumps(task.rows))
            args = [
                "-I",
                "-S",
                str(Path(__file__).with_name("navigate_tool.py").resolve()),
                str(fixture),
                arm,
            ]
            cfg = {"mcpServers": {"glyphwire": {"command": sys.executable, "args": args}}}
        return cfg, task.tool(arm), task.arguments(arm)


def direct(fixture, cli, task):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        project = root / "project"
        project.mkdir()
        env = isolated(root)
        fixture.write(project, task)
        cmd = [cli, "symbols", "--name", task.name, *SCOPES[task.scope]]
        start = time.perf_counter_ns()
        response = subprocess.check_output(
            cmd, cwd=project, env=env, stdin=subprocess.DEVNULL, timeout=30, text=True
        )
        duration = (time.perf_counter_ns() - start) / 1e9
        require(
            response == task.packet("installed") + "\n", "CLI differs from the independent answer"
        )
        return {
            "task_id": task.key,
            "sha256": digest(response),
            "elapsed_seconds": round(duration, 6),
        }


def run(server, args, cli, claude):
    with tempfile.TemporaryDirectory() as tmp:
        fixture = Fixture(prepare(Path(tmp).resolve()))
    info = environment(cli, claude, "native-navigation-v1", ARMS, SEED, cases())
    info["revision"] = REV
    print(dumps(info), flush=True)
    warm = Search("warm", "warm", "check_text")
    direct(fixture, cli, warm)
    for arm in ARMS:
        work = (warm, 0, 0, arm)
        item = observe(server, cli, claude, work, fixture)
        stats = grade(item, work)
        require(stats["delivered"], "symbol preflight tool or arguments incorrect")
        print("preflight", arm, stats["outcome"], stats["elapsed_seconds"], flush=True)
    if args.smoke:
        return
    args.out.mkdir(parents=True, exist_ok=False)
    info["started"] = stamp()
    (args.out / "environment.json").write_text(json.dumps(info, indent=2) + "\n")
    with (args.out / "direct.jsonl").open("x") as saved:
        for task in cases():
            saved.write(dumps(direct(fixture, cli, task)) + "\n")
    print("Verified 37 cold direct CLI calls", flush=True)
    steps = list(schedule())
    with (args.out / "observations.jsonl").open("x") as saved:
        for index, work in enumerate(steps, 1):
            observation = observe(server, cli, claude, work, fixture)
            saved.write(dumps(observation) + "\n")
            saved.flush()
            result = grade(observation, work)
            print(
                f"{index}/{len(steps)}",
                result["task_id"],
                result["rep"],
                result["arm"],
                result["outcome"],
                result["prompt_tokens"],
                result["completion_tokens"],
                result["elapsed_seconds"],
                flush=True,
            )


if __name__ == "__main__":
    launch(run, __doc__)
