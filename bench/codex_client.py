"""Use only Codex discovery and MCP RPCs. Never submit a model turn or use a real home."""

import json
import os
import subprocess
import threading
import time
from contextlib import contextmanager
from itertools import count
from pathlib import Path


def isolated(home):
    env = {
        k: os.environ[k]
        for k in ("PATH", "SystemRoot", "LANG", "TMPDIR", "USER")
        if k in os.environ
    }
    env.update(
        MUSE_NO_AUTO_UPDATE="1",
        DO_NOT_TRACK="1",
        HOME=str(home),
        CODEX_HOME=str(home / ".codex"),
        XDG_CONFIG_HOME=str(home / ".config"),
        XDG_CACHE_HOME=str(home / ".cache"),
        XDG_DATA_HOME=str(home / ".local/share"),
        XDG_STATE_HOME=str(home / ".local/state"),
    )
    if os.getenv("TIKTOKEN_CACHE_DIR"):
        env["TIKTOKEN_CACHE_DIR"] = str(Path(os.environ["TIKTOKEN_CACHE_DIR"]).resolve())
    return env


def _config(project, env, servers, *, required=False):
    config = (
        "analytics.enabled=false\n"
        'model_provider="test"\n'
        'model="glyphwire-local"\n'
        'approval_policy="never"\n'
        'sandbox_mode="read-only"\n'
        '[model_providers.test]\nname="offline"\nbase_url="http://127.0.0.1:1/v1"\nwire_api="responses"\n'
        f'[projects.{json.dumps(str(project))}]\ntrust_level = "trusted"\n'
    )
    for name, (cmd, _) in servers.items():
        section = f"mcp_servers.{json.dumps(name)}"
        config += (
            f"[{section}]\n"
            f"command={json.dumps(cmd[0])}\n"
            f"args={json.dumps(cmd[1:])}\n"
            "startup_timeout_sec=90\ntool_timeout_sec=60\n"
        )
        if required:
            config += "required=true\n"
        if "TIKTOKEN_CACHE_DIR" in env:
            config += (
                f"[{section}.env]\nTIKTOKEN_CACHE_DIR={json.dumps(env['TIKTOKEN_CACHE_DIR'])}\n"
            )
    return config


@contextmanager
def connected(project, env, servers):
    home = Path(env["CODEX_HOME"])
    home.mkdir(exist_ok=True)
    with (home / "config.toml").open("x") as fh:
        fh.write(_config(project, env, servers))
    serial = count()
    with subprocess.Popen(
        ["codex", "app-server", "--listen", "stdio://"],
        cwd=project,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    ) as server:

        def call(method, **params):
            rid = next(serial)
            timeout = threading.Timer(130, server.kill)
            timeout.start()
            try:
                print(
                    json.dumps(dict(method=method, id=rid, params=params)),
                    file=server.stdin,
                    flush=True,
                )
                for line in server.stdout:
                    reply = json.loads(line)
                    if reply.get("id") == rid and "method" not in reply:
                        if "error" in reply:
                            raise RuntimeError(reply["error"])
                        return reply["result"]
                raise RuntimeError("Codex closed before returning " + method)
            finally:
                timeout.cancel()

        try:
            call(
                "initialize",
                capabilities={"experimentalApi": True},
                clientInfo={"name": "glyphwire_check", "title": "Glyphwire", "version": "0.2.0"},
            )
            print('{"method":"initialized","params":{}}', file=server.stdin, flush=True)
            result = call("skills/list", cwds=[str(project)], forceReload=True)
            rows = result["data"][0]["skills"]
            skills = {r["name"] for r in rows if r.get("enabled", True)}
            if servers:
                thread = call(
                    "thread/start",
                    cwd=str(project),
                    ephemeral=True,
                    approvalPolicy="never",
                    sandbox="read-only",
                )
                tid = thread["thread"]["id"]
                for _ in range(80):
                    status = call("mcpServerStatus/list", threadId=tid)
                    tools = {s["name"]: s["tools"] for s in status["data"]}
                    if all(tool in tools.get(name, {}) for name, (_, tool) in servers.items()):
                        break
                    time.sleep(0.25)
                else:
                    raise RuntimeError("Codex did not discover the fixture")

            def invoke(server, tool, **arguments):
                if server not in servers:
                    raise ValueError("expected a temporary fixture")
                reply = call(
                    "mcpServer/tool/call",
                    threadId=tid,
                    server=server,
                    tool=tool,
                    arguments=arguments,
                )
                if reply.get("isError") or len(reply["content"]) != 1:
                    raise RuntimeError("fixture call failed")
                return reply["content"][0]["text"]

            yield skills, invoke
        finally:
            server.stdin.close()
            try:
                server.wait(timeout=8)
            except subprocess.TimeoutExpired:
                server.terminate()
                try:
                    server.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()
