"""Serve only an in-memory snapshot of the generated table fixtures over stdio."""

import json
import sys
from pathlib import Path


def main():
    samples = json.loads(Path(sys.argv[1]).read_text())
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        method, params = msg["method"], msg.get("params", {})
        reply = {"jsonrpc": "2.0", "id": msg["id"]}
        if method == "initialize":
            reply["result"] = {
                "protocolVersion": params["protocolVersion"],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "tables", "version": "1"},
            }
        elif method == "tools/list":
            reply["result"] = {
                "tools": [
                    {
                        "name": "entries",
                        "description": "Read a synthetic table.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "sample": {"type": "string"},
                                "where": {"type": "object"},
                            },
                            "required": ["sample"],
                            "additionalProperties": False,
                        },
                    }
                ]
            }
        elif (
            method == "tools/call"
            and params.get("name") == "entries"
            and params["arguments"].get("sample") in samples
        ):
            text = samples[params["arguments"]["sample"]]
            reply["result"] = {"content": [{"type": "text", "text": text}]}
        elif method == "ping":
            reply["result"] = {}
        else:
            reply["error"] = {"code": -32601, "message": "Unknown method or sample"}
        print(json.dumps(reply, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
