"""Check real host discovery and a loopback-only Codex MCP round trip. No model calls."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

sys.path.insert(0, os.fspath(Path(__file__).resolve().parents[1]))
from bench.codex_client import connected, isolated  # noqa: E402


def codex(project, env, cli, mcp=False):
    servers = {}
    if mcp:
        config = subprocess.check_output(
            [cli, "config", "--host", "codex", "--demo"], cwd=project, env=env, text=True
        )
        spec = tomllib.loads(config)["mcp_servers"]["glyphwire"]
        command = [spec["command"], *spec["args"]]
        servers["synthetic"] = (command, "checks")
    with connected(project, env, servers) as (skills, invoke):
        if "glyphwire" not in skills:
            raise ValueError("Codex did not discover the project skill")
        print("Codex skills/list discovered Glyphwire", flush=True)
        if mcp:
            until = time.monotonic() + 60
            original = invoke("synthetic", "original")
            while invoke("synthetic", "checks") == original:
                if time.monotonic() >= until:
                    raise ValueError("MCP tokenizer unavailable, install the tokens extra")
                time.sleep(0.5)
            observed = [
                invoke("synthetic", name) for name in ("original", "checks", "checks", "original")
            ]
            verify_tools(observed, cli, project, env)


def verify_tools(observed, cli, project, env):
    original, compact, repeat, final = observed
    if compact != repeat or original != final or len(compact.encode()) >= len(original.encode()):
        raise ValueError("MCP identity or reduction failed")
    restored = subprocess.check_output(
        [cli, "expand", "--kind", "tree"], input=compact, text=True, cwd=project, env=env
    )
    if restored.strip() != original or [
        r["test_id"] for r in json.loads(original) if r["test_status"] == "failed"
    ] != [7]:
        raise ValueError("MCP content changed")
    print(
        f"MCP tool calls verified, {len(original.encode())} to {len(compact.encode())} bytes, failed ID 7",
        flush=True,
    )


def muse(project, env):
    for command in (
        ["validate", str(project / ".agents/skills/glyphwire")],
        ["list", "--source", "project", "--workspace", str(project), "--trust-workspace"],
    ):
        proc = subprocess.run(
            ["muse", "skills", *command, "--json"],
            cwd=project,
            env=env,
            capture_output=True,
            check=True,
            text=True,
            timeout=60,
        )
        if command[0] == "list" and "glyphwire" not in json.dumps(json.loads(proc.stdout)):
            raise ValueError("Muse did not discover the project skill")
        print(f"Muse skills {command[0]} found no discovery error", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hosts", nargs="+", choices=("codex", "muse"))
    parser.add_argument(
        "--mcp", action="store_true", help="also call both synthetic MCP tools in Codex"
    )
    parser.add_argument("--cli", default="glyphwire")
    args = parser.parse_args()
    cli = shutil.which(args.cli)
    if not cli:
        parser.error("install the Glyphwire CLI first")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        project = root / "project"
        project.mkdir()
        home = root / "home"
        home.mkdir()
        env = isolated(home)
        Path(env["CODEX_HOME"]).mkdir()
        for host in args.hosts:
            exe = shutil.which(host)
            if not exe:
                parser.error(f"{host} must already be installed")
            print(
                host,
                subprocess.check_output([exe, "--version"], env=env, text=True).strip(),
                flush=True,
            )
        subprocess.run(["git", "init", "-q"], cwd=project, env=env, check=True)
        subprocess.run(
            [str(Path(cli).resolve()), "install", "shared"], cwd=project, env=env, check=True
        )
        for host in args.hosts:
            if host == "codex":
                codex(project, env, str(Path(cli).resolve()), args.mcp)
            else:
                muse(project, env)


if __name__ == "__main__":
    main()
