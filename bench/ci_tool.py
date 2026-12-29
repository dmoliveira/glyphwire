"""Serve synthetic CI results from memory. A client can only name a build and a suite."""

import json
import sys
from pathlib import Path

SUITES = ("unit", "roundtrip")
NAMES = {"unit": "unit checks", "roundtrip": "round-trip checks"}
TOOLS = [
    {
        "name": suite + "_log",
        "description": f"Read the CI job results for {NAMES[suite]} in one build.",
        "inputSchema": {
            "type": "object",
            "properties": {"build": {"type": "integer", "description": "The build number."}},
            "required": ["build"],
            "additionalProperties": False,
        },
    }
    for suite in SUITES
]


def format_log(rows, short=False):
    # These fixed fixtures use only single-line alphanumeric, hyphen and dot values.
    if short:
        return "\t".join(rows[0]) + "\n" + "".join("\t".join(row.values()) + "\n" for row in rows)
    return "".join(" ".join(f"{k}={v}" for k, v in row.items()) + "\n" for row in rows)


def answer(data, name, args, short):
    if (
        type(args) is not dict
        or list(args) != ["build"]
        or type(args["build"]) is not int
        or name not in {t["name"] for t in TOOLS}
        or str(args["build"]) not in data
    ):
        return "Unknown suite or build"
    return format_log(data[str(args["build"])][name], short)


def serve(samples, short):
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
                "serverInfo": {"name": "ci", "version": "1"},
            }
        elif method == "tools/list":
            reply["result"] = {"tools": TOOLS}
        elif method == "tools/call":
            text = answer(samples, params.get("name"), params.get("arguments"), short)
            reply["result"] = {"content": [{"type": "text", "text": text}]}
        elif method == "ping":
            reply["result"] = {}
        else:
            reply["error"] = {"code": -32601, "message": "Unknown method"}
        print(json.dumps(reply, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    serve(json.loads(Path(sys.argv[1]).read_text()), sys.argv[2] == "tsv")
