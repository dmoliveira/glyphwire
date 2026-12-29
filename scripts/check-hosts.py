"""Optional discovery smoke checks. Never starts a model turn or sends a prompt."""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path


def codex(project, env):
    home = Path(env["CODEX_HOME"])
    home.mkdir(exist_ok=True)
    (home / "config.toml").write_text(
        f'[projects.{json.dumps(str(project))}]\ntrust_level = "trusted"\n'
    )
    init = {
        "method": "initialize",
        "id": 0,
        "params": {
            "clientInfo": {"name": "glyphwire_check", "title": "Glyphwire", "version": "0.2.0"}
        },
    }
    request = {
        "method": "skills/list",
        "id": 1,
        "params": {"cwds": [str(project)], "forceReload": True},
    }
    with subprocess.Popen(
        ["codex", "app-server", "--listen", "stdio://"],
        cwd=project,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    ) as server:
        timeout = threading.Timer(60, server.kill)
        timeout.start()

        def call(data):
            print(json.dumps(data), file=server.stdin, flush=True)
            if "id" not in data:
                return
            for line in server.stdout:
                reply = json.loads(line)
                if reply.get("id") == data["id"]:
                    if "error" in reply:
                        raise RuntimeError(reply["error"])
                    return reply["result"]
            raise RuntimeError("Codex closed before returning " + data["method"])

        try:
            call(init)
            call({"method": "initialized", "params": {}})
            result = call(request)
        finally:
            server.stdin.close()
            try:
                server.wait(timeout=8)
            except subprocess.TimeoutExpired:
                server.terminate()
                server.wait(timeout=10)
            timeout.cancel()
    rows = result["data"][0]["skills"]
    hit = [r for r in rows if r["name"] == "glyphwire" and r.get("enabled", True)]
    if not hit:
        raise ValueError("Codex did not discover the project skill")
    print("Codex skills/list discovered Glyphwire", flush=True)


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
        env = {
            k: os.environ[k]
            for k in ("PATH", "SystemRoot", "LANG", "TMPDIR", "USER")
            if k in os.environ
        }
        env.update(
            MUSE_NO_AUTO_UPDATE="1",
            HOME=str(home),
            CODEX_HOME=str(home / ".codex"),
            XDG_CONFIG_HOME=str(home / ".config"),
        )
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
            {"codex": codex, "muse": muse}[host](project, env)


if __name__ == "__main__":
    main()
