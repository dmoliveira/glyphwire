"""Offline stdio fixture for checking a client integration. Only synthetic records."""

import json
import sys

from ._version import VERSION


def call(message, *, envelope=False):
    method = message["method"]
    params = message.get("params", {})
    if method == "initialize":
        return {
            "protocolVersion": params.get("protocolVersion", "2025-06-18"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "glyphwire-fixture", "version": VERSION},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {
            "tools": [
                {
                    "name": name,
                    "description": "Return 12 synthetic CI records.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {},
                        "additionalProperties": False,
                    },
                }
                for name in ["checks", "original"]
            ]
        }
    if method == "tools/call" and params.get("name") in ("checks", "original"):
        rows = [
            {
                "test_id": i,
                "worker_name": "builder",
                "test_status": "failed" if i == 7 else "passed",
            }
            for i in range(12)
        ]
        # Some MCP clients infer structuredContent from JSON text and require an object.
        data = {"checks": rows} if envelope else rows
        return {"content": [{"type": "text", "text": json.dumps(data, separators=(",", ":"))}]}
    raise KeyError("unknown method")


def main(*, envelope=False):
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        reply = {"jsonrpc": "2.0", "id": msg["id"]}
        try:
            reply["result"] = call(msg, envelope=envelope)
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Unknown method"}
        print(json.dumps(reply, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
