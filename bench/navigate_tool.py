"""Read-only controls for the native CLI symbol experiment. No git or filesystem arguments."""

import json
import sys
from pathlib import Path


def tools(mode):
    lookup = mode == "literal"
    return [
        {
            "name": "find_symbol" if lookup else "list_symbols",
            "description": (
                "Find an exact top-level Python class or function name in the configured startup snapshot. Returns a location, missing or ambiguous. Reload after edits."
                if lookup
                else "List all top-level Python classes and functions in the configured startup snapshot with names, paths and line numbers."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {"name": {"type": "string", "minLength": 1, "maxLength": 512}}
                if lookup
                else {},
                "required": ["name"] if lookup else [],
                "additionalProperties": False,
            },
            "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
        }
    ]


def packet(rows, mode, args):
    if (
        mode == "literal"
        and type(args) is dict
        and list(args) == ["name"]
        and isinstance(args["name"], str)
        and args["name"].isidentifier()
    ):
        matches = [r for r in rows if r["name"] == args["name"]]
        if not matches:
            return "MISSING"
        if len(matches) > 1:
            return "AMBIGUOUS"
        return f"{matches[0]['path']}:{matches[0]['line']}"
    if args == {} and mode == "text":
        return "\n".join(
            f"{row['id']} {row['path']}:{row['line']} {row['kind']} {row['name']}" for row in rows
        )
    if args == {} and mode == "index":
        return json.dumps(rows, separators=(",", ":"))
    raise ValueError("invalid request")


def respond(msg, rows, mode):
    method = msg["method"]
    params = msg.get("params", {})
    if method == "initialize":
        return {
            "protocolVersion": params["protocolVersion"],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "symbols", "version": "1"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": tools(mode)}
    if method == "tools/call" and params.get("name") == tools(mode)[0]["name"]:
        return {
            "content": [{"type": "text", "text": packet(rows, mode, params.get("arguments", {}))}]
        }
    raise ValueError("unknown tool or method")


if __name__ == "__main__":
    rows = json.loads(Path(sys.argv[1]).read_text())
    mode = sys.argv[2]
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        reply = {"jsonrpc": "2.0", "id": msg["id"]}
        try:
            reply["result"] = respond(msg, rows, mode)
        except (KeyError, ValueError):
            reply["error"] = {"code": -32602, "message": "Invalid tool request"}
        print(json.dumps(reply, separators=(",", ":")), flush=True)
