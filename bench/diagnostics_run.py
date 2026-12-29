"""Run the fixed Ruff study with Claude Code and the local Messages relay."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

from glyphwire import compact, counter, expand_compact

from .delivery import dumps, require
from .diagnostics import ARMS, PILOT, RUFF, SEED, TOOL, cases, schedule
from .diagnostics_tool import lint
from .live import stamp
from .native_run import environment, launch, observe, version
from .native_score import grade


def executable():
    local = Path(sys.executable).with_name("ruff")
    path = shutil.which("ruff") if not local.is_file() else str(local)
    if not path or version(path) != RUFF:
        raise ValueError("use the development environment with the pinned Ruff")
    return str(Path(path).absolute())


class Fixture:
    def __init__(self, ruff):
        self.ruff = ruff

    def __call__(self, cli, env, project, task, arm):
        file = project / "reports.py"
        file.write_text(task.source, encoding="ascii")
        cmd = [
            sys.executable,
            "-I",
            "-S",
            str(Path(__file__).with_name("diagnostics_tool.py").resolve()),
            self.ruff,
            str(file),
            arm,
        ]
        if arm in ("fields", "json"):
            text = subprocess.check_output(
                [
                    cli,
                    "config",
                    "--host",
                    "claude",
                    "--startup-wait",
                    "15",
                    "--tool",
                    "lint=" + arm,
                    "--",
                    *cmd,
                ],
                cwd=project,
                env=env,
                text=True,
                timeout=30,
                stdin=subprocess.DEVNULL,
            )
            entry = json.loads(text)
            if "TIKTOKEN_CACHE_DIR" in env:
                entry["mcpServers"]["glyphwire"]["env"] = {
                    "TIKTOKEN_CACHE_DIR": env["TIKTOKEN_CACHE_DIR"]
                }
        else:
            entry = {"mcpServers": {"glyphwire": {"command": cmd[0], "args": cmd[1:]}}}
        return entry, TOOL, {}


def verify(ruff, count):
    # Verify the tool's columns, line numbers and text against the independent AST.
    for task in [*cases(), cases(PILOT)[0]]:
        for arm in ("raw", "concise", "minified"):
            observed = lint(ruff, task.source, arm)
            require(observed == task.packet(arm), "unexpected Ruff output " + arm)
        for arm in ("json", "fields"):
            packed = compact(task.packet("raw"), count, format=arm)
            require(
                packed.text == task.packet(arm)
                and expand_compact(packed.text, packed.kind) == task.packet("minified"),
                "unexpected diagnostic representation",
            )


def run(server, args, cli, claude):
    import tiktoken

    tool = executable()
    verify(tool, counter())
    fixture = Fixture(tool)
    info = environment(cli, claude, "native-diagnostics-v1", ARMS, SEED, cases())
    info.update(ruff=RUFF, tiktoken=tiktoken.__version__, wait=15)
    print(dumps(info), flush=True)
    for arm in ARMS:
        work = cases(PILOT)[0], 0, 0, arm
        stats = grade(observe(server, cli, claude, work, fixture), work)
        require(stats["delivered"], "preflight delivery failed")
        print("preflight", arm, stats["outcome"], stats["elapsed_seconds"], flush=True)
    if args.smoke:
        return
    args.out.mkdir(parents=True, exist_ok=False)
    info["started"] = stamp()
    (args.out / "environment.json").write_text(json.dumps(info, indent=2) + "\n")
    steps = list(schedule())
    with (args.out / "observations.jsonl").open("x") as saved:
        for index, work in enumerate(steps, 1):
            item = observe(server, cli, claude, work, fixture)
            saved.write(dumps(item) + "\n")
            saved.flush()
            result = grade(item, work)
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
