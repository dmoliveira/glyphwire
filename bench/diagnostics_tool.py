"""One read-only Ruff invocation per call, limited to the harness's synthetic stdin."""

import json
import os
import subprocess
import sys
from pathlib import Path


def lint(executable, source, arm):
    mode = "concise" if arm == "concise" else "json"
    env = {**os.environ, "NO_COLOR": "1", "RAYON_NUM_THREADS": "1"}
    result = subprocess.run(
        [
            executable,
            "check",
            "--isolated",
            "--no-cache",
            "--select",
            "F821",
            "--output-format",
            mode,
            "-",
        ],
        env=env,
        input=source,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 1 or result.stderr:
        raise ValueError("Ruff failed or found no diagnostics")
    if arm == "minified":
        return json.dumps(json.loads(result.stdout), ensure_ascii=False, separators=(",", ":"))
    return result.stdout


def call(message, exe, source, arm):
    method = message["method"]
    params = message.get("params", {})
    if method == "initialize":
        return dict(
            protocolVersion=params["protocolVersion"],
            capabilities={"tools": {}},
            serverInfo={"name": "lint-results", "version": "1"},
        )
    if method == "tools/list":
        return {
            "tools": [
                dict(
                    name="lint",
                    description="Read Ruff diagnostics for the current Python file.",
                    inputSchema=dict(type="object", properties={}, additionalProperties=False),
                )
            ]
        }
    if method == "ping":
        return {}
    if (
        method == "tools/call"
        and params.get("name") == "lint"
        and params.get("arguments", {}) == {}
    ):
        return {"content": [dict(type="text", text=lint(exe, source, arm))]}
    raise ValueError("unsupported")


def main():
    exe, file, arm = sys.argv[1:]
    text = Path(file).read_text(encoding="ascii")
    for line in sys.stdin:
        req = json.loads(line)
        if "id" not in req:
            continue
        reply = {"jsonrpc": "2.0", "id": req["id"]}
        try:
            reply["result"] = call(req, exe, text, arm)
        except (ValueError, OSError, KeyError, subprocess.SubprocessError):
            reply["error"] = {"code": -32603, "message": "Invalid request or lint operation failed"}
        print(json.dumps(reply, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
