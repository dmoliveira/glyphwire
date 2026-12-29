"""One read-only CI result. Started by the host with a fixed synthetic fixture."""

import json
import sys
from pathlib import Path

CHECKS = {
    "name": "checks",
    "description": "Read the test results for the current Python function.",
    "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
}


def call(msg, text):
    method = msg["method"]
    params = msg.get("params", {})
    if method == "initialize":
        return {
            "protocolVersion": params["protocolVersion"],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "test-results", "version": "1"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [CHECKS]}
    if (
        method == "tools/call"
        and params.get("name") == "checks"
        and params.get("arguments", {}) == {}
    ):
        return {"content": [{"type": "text", "text": text}]}
    raise ValueError("unknown method or arguments")


def main():
    text = Path(sys.argv[1]).read_bytes().decode("ascii")
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        reply = {"jsonrpc": "2.0", "id": msg["id"]}
        try:
            reply["result"] = call(msg, text)
        except (KeyError, ValueError):
            reply["error"] = {"code": -32601, "message": "Unsupported request"}
        print(json.dumps(reply, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
