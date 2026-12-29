"""Serve a fixed, read-only symbol index from one Git revision over MCP stdio."""

import json
import re
import subprocess
import sys
from pathlib import Path
from string import ascii_uppercase

REV = "971217be10dff2bbfcbf20ba105d3f690c9ad393"
SCOPES = {
    "encoding": ["glyphwire/actions.py", "glyphwire/records.py", "glyphwire/selection.py"],
    "adapters": [
        "glyphwire/mcp.py",
        "glyphwire/install.py",
        "glyphwire/request.py",
        "glyphwire/lookup.py",
    ],
    "formats": ["glyphwire/compact.py", "glyphwire/labels.py", "glyphwire/rowwise.py"],
    "analysis": ["bench/stats.py", "bench/report.py", "bench/audit.py"],
    "warm": ["glyphwire/_json.py"],
}
SOURCE = Path(__file__).resolve().parents[1]
SNAPSHOT = SOURCE / "results/control-inputs/symbols.json"


def search(scope):
    # MCP arguments can only select one of the reviewed groups. Git always reads
    # the named object, even if the checkout has local changes or personal files.
    args = [
        "git",
        "--no-pager",
        "-C",
        str(SOURCE),
        "grep",
        "--threads=1",
        "--no-color",
        "--no-textconv",
        "--full-name",
        "-n",
        "-E",
        r"^(class|def) [A-Za-z_]",
        REV,
        "--",
        *SCOPES[scope],
    ]
    raw = subprocess.check_output(args, text=True, timeout=30)
    rows = []
    for i, line in enumerate(raw.splitlines()):
        rev, path, number, code = line.split(":", 3)
        decl = re.match(r"^(class|def) ([A-Za-z_]\w*)\b", code)
        if rev != REV or path not in SCOPES[scope] or not decl or i >= 26:
            raise ValueError("unexpected Git result")
        rows.append(
            dict(id=ascii_uppercase[i], path=path, line=int(number), kind=decl[1], name=decl[2])
        )
    if not rows:
        raise ValueError("empty symbol index")
    return rows


def serialize(rows, text=False):
    if text:
        return "\n".join(f"{r['id']} {r['path']}:{r['line']} {r['kind']} {r['name']}" for r in rows)
    return json.dumps(rows, separators=(",", ":"))


def invoke(method, params, short):
    if method == "initialize":
        return {
            "protocolVersion": params["protocolVersion"],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "fixed-symbols", "version": "1"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {
            "tools": [
                {
                    "name": "entries",
                    "description": "List the top-level symbols in one Git scope.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {"scope": {"type": "string", "enum": list(SCOPES)}},
                        "required": ["scope"],
                        "additionalProperties": False,
                    },
                }
            ]
        }
    if method == "tools/call" and params.get("name") == "entries":
        args = params["arguments"]
        if (
            type(args) is dict
            and set(args) == {"scope"}
            and type(args["scope"]) is str
            and args["scope"] in SCOPES
        ):
            return {"content": [{"type": "text", "text": serialize(search(args["scope"]), short)}]}
    raise ValueError("unsupported method or scope")


if __name__ == "__main__":
    if sys.argv[1:] == ["--freeze"]:
        captured = {k: search(k) for k in SCOPES}
        with SNAPSHOT.open("x", encoding="utf-8") as out:
            json.dump(captured, out, indent=2)
            print(file=out)
    elif sys.argv[1:] in (["json"], ["text"]):
        for line in sys.stdin:
            msg = json.loads(line)
            if "id" not in msg:
                continue
            reply = {"jsonrpc": "2.0", "id": msg["id"]}
            try:
                reply["result"] = invoke(
                    msg["method"], msg.get("params", {}), sys.argv[1] == "text"
                )
            except (KeyError, ValueError):
                reply["error"] = {"code": -32602, "message": "Unknown method or scope"}
            print(json.dumps(reply, separators=(",", ":")), flush=True)
    else:
        raise SystemExit("choose json, text or --freeze")
