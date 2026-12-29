"""Read-only local MCP menu. Clients choose a registered key, never a file or query."""

import os
import stat
import sys
from pathlib import Path

from ._json import MAX_BYTES, dump, load
from ._stdio import serve_tool
from ._version import VERSION
from .reads import ReadMenu, checked_read

NAME = "verified_read"


def snapshot_file(source):
    """Open one operator-selected regular JSON file once at startup."""
    path = Path(source)
    if path.suffix != ".json" or path.is_symlink() or not path.is_file():
        raise ValueError("expected regular snapshot")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
            raise ValueError("expected bounded file")
        menu = ReadMenu(load(stream.read(MAX_BYTES + 1).decode()))
    return path.resolve(strict=True), menu


def call(menu, method, params):
    if method == "initialize":
        return {
            "protocolVersion": params.get("protocolVersion", "2025-06-18"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "glyphwire-reads", "version": VERSION},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {
            "tools": [
                {
                    "name": NAME,
                    "description": "Read a registered question on the startup snapshot. Return only the value for answer, no match for missing, or ask for clarification on defer. Reload when data changes.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {"key": {"type": "string", "enum": list(menu.keys)}},
                        "required": ["key"],
                        "additionalProperties": False,
                    },
                    "annotations": {
                        "readOnlyHint": True,
                        "destructiveHint": False,
                        "openWorldHint": False,
                    },
                }
            ]
        }
    if method != "tools/call" or params.get("name") != NAME:
        raise KeyError("unsupported method or tool")
    args = params.get("arguments")
    if type(args) is not dict or set(args) != {"key"} or args["key"] not in menu.keys:
        raise ValueError("expected a registered name")
    return {"content": [{"type": "text", "text": dump(menu.resolve([args["key"]]))}]}


def run(args):
    if args.serve is not None:
        _, menu = snapshot_file(args.serve)
        serve_tool(menu, call, "Expected a registered key only")
        return
    data = load(sys.stdin.buffer.read(MAX_BYTES + 1).decode())
    result = ReadMenu(data).resolve(args.key) if args.key else checked_read(data)
    print(dump(result))
