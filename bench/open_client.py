"""Keep a disposable OpenCode client open through project initialization."""

import json
import os
import secrets
import socket
import subprocess
import tempfile
import time
from pathlib import Path


def opencode(project, env, run, ready=None):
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
                if server.poll() is not None:
                    raise ValueError("OpenCode loopback startup failed")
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
                        return ready(url) if ready else None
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
