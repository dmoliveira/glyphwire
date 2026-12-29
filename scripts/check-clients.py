"""Smoke-test installed client CLIs in isolated temporary projects, without a model turn."""

import argparse
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

sys.path.insert(0, os.fspath(Path(__file__).resolve().parents[1]))
from bench.codex_client import isolated  # noqa: E402

PROGRAMS = {
    "claude": "claude",
    "copilot": "copilot",
    "cline": "cline",
    "vibe": "vibe",
    "gemini": "gemini",
    "antigravity": "agy",
    "cursor": "cursor-agent",
    "muse": "muse",
    "opencode": "opencode",
}


def check(condition, label):
    if not condition:
        raise ValueError(f"could not verify {label}")


def opencode(project, env, run):
    # V2 loads project config asynchronously. Poll one long-lived loopback server.
    # A new --standalone process on every poll can keep returning an empty list.
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    env["OPENCODE_PASSWORD"] = secrets.token_urlsafe(32)
    with tempfile.TemporaryFile(mode="w+b") as log:
        server = subprocess.Popen(
            ["opencode", "serve", "--hostname", "127.0.0.1", "--port", str(port)],
            cwd=project,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
        )
        try:
            until = time.monotonic() + 180
            expected = project / ".agents/skills/glyphwire/SKILL.md"
            while time.monotonic() < until:
                check(server.poll() is None, "OpenCode loopback startup")
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=1):
                        pass
                except OSError:
                    time.sleep(0.5)
                    continue
                # Some releases issue a random password at startup even when a
                # password was supplied. Only read the child process's own log.
                # pread avoids altering the file offset shared with the child.
                if hasattr(os, "pread"):
                    message = os.pread(log.fileno(), 8192, 0).decode(errors="replace")
                    for line in message.splitlines():
                        if line.startswith("password "):
                            env["OPENCODE_PASSWORD"] = line.split()[1]
                try:

                    def query(endpoint):
                        return json.loads(
                            run("opencode", "api", "--server", url, "GET", f"/api/{endpoint}")
                        )["data"]

                    # Prompt the server to initialize this project and wait for the result.
                    run("opencode", "mcp", "list", "--server", url)
                    skills = query("skill")
                    tools = query("mcp")
                    if any(
                        s["name"] == "glyphwire" and Path(s["path"]) == expected for s in skills
                    ) and any(
                        t["name"] == "glyphwire" and t["status"]["status"] == "connected"
                        for t in tools
                    ):
                        return
                except (subprocess.CalledProcessError, json.JSONDecodeError):
                    pass
                time.sleep(1.0)
            raise ValueError("OpenCode did not load the skill and connect in time")
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


def verify(root, cli, target):
    program = PROGRAMS[target]
    home, project = root / "home", root / "project"
    home.mkdir()
    project.mkdir()
    env = isolated(home)
    env.update(
        CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
        DISABLE_AUTOUPDATER="1",
        GEMINI_CLI_NO_UPDATE="1",
        COPILOT_AUTO_UPDATE="false",
        CI="1",
        OPENCODE_DISABLE_AUTOUPDATE="1",
        OPENCODE_DISABLE_MODELS_FETCH="true",
        DISABLE_TELEMETRY="1",
        NO_COLOR="1",
    )

    if target == "vibe":
        env["VIBE_HOME"] = str(home / ".vibe")

    def run(*cmd):
        result = subprocess.run(
            list(cmd), cwd=project, env=env, capture_output=True, text=True, timeout=180, check=True
        )
        if cmd[-1] == "--version":
            return result.stdout or result.stderr
        return result.stdout if result.stdout.strip() else result.stderr

    run("git", "init", "-q")
    version = run(program, "--version").strip().splitlines()[0]
    print(target, version, flush=True)
    run(cli, "install", target)
    run(cli, "doctor", target)
    dialect = "cline-cli" if target == "cline" else target
    rendered = run(cli, "config", "--host", dialect, "--demo")
    config = tomllib.loads(rendered) if target == "vibe" else json.loads(rendered)
    if target == "opencode":
        (project / "opencode.json").write_text(json.dumps(config))
        sources = json.loads(run(program, "debug", "config", "--standalone"))
        check(
            any(source.get("info", {}).get("mcp") == config["mcp"] for source in sources),
            "v2 project config",
        )
        opencode(project, env, run)
        status = "v2 project config loaded, skill discovered and demo connected"
    else:
        if target == "vibe":
            [spec] = config["mcp_servers"]
        elif target == "cline":
            spec = config["mcpServers"]["glyphwire"]["transport"]
        else:
            spec = config["mcpServers"]["glyphwire"]
        command, args = spec["command"], spec["args"]
        if target == "claude":
            run(program, "mcp", "add-json", "--scope", "local", "glyphwire", json.dumps(spec))
            info = run(program, "mcp", "get", "glyphwire")
            check(
                re.search(r"Status:.*\bConnected\b", info) and "checks=json" in info,
                "connected demo",
            )
            status = "local demo connected"
        elif target == "cline":
            reply = json.loads(
                run(program, "mcp", "add", "--yes", "--json", "glyphwire", "--", command, *args)
            )
            expected = dict(type="stdio", command=command, args=args)
            file = home / ".cline/data/settings/cline_mcp_settings.json"
            saved = json.loads(file.read_text())["mcpServers"]["glyphwire"]
            check(
                reply["status"] == "installed"
                and reply["transport"] == saved["transport"] == spec == expected,
                "Cline transport",
            )
            run(program, "mcp", "remove", "--json", "glyphwire")
            check(
                not file.exists()
                or "glyphwire" not in json.loads(file.read_text()).get("mcpServers", {}),
                "Cline removal",
            )
            status = "registered and removed the exact stdio command"
        elif target == "vibe":
            python = Path(shutil.which("vibe")).resolve().with_name("python")
            check(python.is_file(), "install Vibe in a Python virtual environment")
            result = run(
                str(python), "-I", str(Path(__file__).resolve().with_name("check-vibe-skill.py"))
            )
            check("PASS trusted project" in result, "Vibe skill discovery")
            run(
                program,
                "mcp",
                "add",
                "glyphwire",
                "--transport",
                "stdio",
                "--command",
                command,
                *["--arg=" + a for a in args],
            )
            file = home / ".vibe/config.toml"
            saved = tomllib.loads(file.read_text())["mcp_servers"]
            check(
                saved
                == config["mcp_servers"]
                == [dict(name="glyphwire", transport="stdio", command=command, args=args)],
                "Vibe saved command",
            )
            run(program, "mcp", "remove", "glyphwire")
            check(
                not file.exists() or not tomllib.loads(file.read_text()).get("mcp_servers"),
                "Vibe removal",
            )
            status = (
                "trusted project only, explicit skill, exact prompt, stdio registration and removal"
            )
        elif target == "copilot":
            folder = home / ".copilot"
            folder.mkdir(exist_ok=True)
            (folder / "mcp-config.json").write_text(json.dumps(config))
            check(
                re.search(r"Project skills:\s+glyphwire\b", run(program, "skill", "list")),
                "project skill",
            )
            info = run(program, "mcp", "get", "glyphwire")
            check(
                re.search(r"Status:\s*Enabled", info) and "checks=json" in info, "registered demo"
            )
            check("original" in info and "checks" in info, "explicit tool names")
            status = "project skill discovered and both demo tools registered"
        elif target == "gemini":
            folder = home / ".gemini"
            folder.mkdir(exist_ok=True)
            (folder / "settings.json").write_text(json.dumps(config))
            (folder / "trustedFolders.json").write_text(json.dumps({str(project): "TRUST_FOLDER"}))
            info = run(program, "skills", "list", "--all")
            check("glyphwire [Enabled]" in info and str(project) in info, "enabled project skill")
            info = run(program, "mcp", "list")
            check(re.search(r"glyphwire:.*\bConnected\b", info), "connected demo")
            status = "project skill enabled and demo connected"
        elif target == "muse":
            run(program, "mcp", "add", "glyphwire", "--user", "--", command, *args)
            servers = json.loads(run(program, "mcp", "list", "--user", "--json"))["servers"]
            check(any(s["name"] == "glyphwire" and s["enabled"] for s in servers), "enabled demo")
            status = "user demo registered in temporary home"
        elif target == "antigravity":
            run(program, "mcp", "add", "glyphwire", "--", command, *args)
            check(
                re.search(r"glyphwire\s+stdio\s+enabled", run(program, "mcp", "list")),
                "enabled demo",
            )
            status = "stdio demo registered"
        elif target == "cursor":
            run(program, "mcp", "add", "glyphwire", command, "--", *args)
            info = run(program, "mcp", "list-tools", "glyphwire")
            check(
                all(re.search(rf"- {name}\b", info) for name in ("checks", "original")),
                "tool discovery",
            )
            status = "cursor-agent listed both tools (CLI only, see actual binary version above)"
    run(cli, "uninstall", target)
    print(f"PASS {target} · {status}", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("targets", nargs="+", choices=tuple(PROGRAMS))
    p.add_argument("--cli", default="glyphwire")
    args = p.parse_args()
    cli = shutil.which(args.cli)
    if not cli:
        p.error("install the wheel or point --cli at an installed glyphwire")
    failed = []
    for target in args.targets:
        if not shutil.which(PROGRAMS[target]):
            print(f"Missing client {PROGRAMS[target]}", file=sys.stderr)
            failed.append(target)
            continue
        with tempfile.TemporaryDirectory(prefix="gw-test-") as tmp:
            try:
                verify(Path(tmp).resolve(), str(Path(cli).resolve()), target)
            except (ValueError, subprocess.SubprocessError, OSError) as exc:
                failed.append(target)
                print("FAIL", target, str(exc)[:300], file=sys.stderr, flush=True)
    if failed:
        p.error("checks failed for " + ", ".join(failed))


if __name__ == "__main__":
    main()
