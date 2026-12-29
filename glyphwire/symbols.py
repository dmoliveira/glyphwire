"""Read-only, exact top-level Python symbol lookup over operator-selected files."""

import ast
import keyword
import sys
from pathlib import Path

from ._json import MAX_BYTES, dump, load
from ._version import VERSION
from .records import MAX_ROWS

MAX_FILES = 128
MAX_SOURCE = 8 * MAX_BYTES
NAME = "find_symbol"


def selected_files(root, files):
    """Choose the files at startup only. Never accept paths from an MCP call."""
    if not 1 <= len(files) <= MAX_FILES:
        raise ValueError("provide between 1 and 128 Python files")
    seen = set()
    paths = []
    for item in files:
        rel = Path(item)
        if (
            rel.anchor
            or ".." in rel.parts
            or rel.suffix != ".py"
            or not item.isprintable()
            or len(item.encode()) > 4096
        ):
            raise ValueError("provide printable relative .py paths inside the project")
        path = root
        for part in rel.parts:
            path /= part
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                raise ValueError("symlinks and junctions are outside the symbol index")
        if not path.is_file() or not path.resolve().is_relative_to(root):
            raise ValueError("expected an existing project file")
        stat = path.stat()
        identity = (stat.st_dev, stat.st_ino)
        if identity in seen:
            raise ValueError("duplicate input file")
        seen.add(identity)
        paths.append(rel.as_posix())
    return paths


def snapshot(root, files):
    """Parse direct module definitions. No imports, evaluation, recursion or globbing."""
    root = Path(root).resolve(strict=True)
    index = {}
    used = 0
    definitions = 0
    for rel in selected_files(root, files):
        with (root / rel).open("rb") as source:
            data = source.read(min(MAX_BYTES, MAX_SOURCE - used) + 1)
        used += len(data)
        if len(data) > MAX_BYTES or used > MAX_SOURCE:
            raise ValueError("source limit is 1 MiB per file and 8 MiB overall")
        try:
            tree = ast.parse(data.decode("utf-8-sig"))
        except (SyntaxError, UnicodeError, ValueError, RecursionError, OverflowError) as exc:
            raise ValueError("expected valid UTF-8 Python source") from exc
        for node in tree.body:
            kind = {
                ast.FunctionDef: "def",
                ast.AsyncFunctionDef: "async def",
                ast.ClassDef: "class",
            }.get(type(node))
            if kind:
                definitions += 1
                if definitions > MAX_ROWS:
                    raise ValueError("too many module definitions")
                index.setdefault(node.name, []).append((rel, node.lineno, kind))
    return index


def find(index, name):
    if (
        type(name) is not str
        or len(name.encode()) > 512
        or not name.isidentifier()
        or keyword.iskeyword(name)
    ):
        raise ValueError("expected one Python identifier")
    matches = index.get(name, ())
    if not matches:
        return {"status": "missing"}
    if len(matches) != 1:
        return {"status": "ambiguous", "matches": len(matches)}
    path, line, kind = matches[0]
    return {"status": "found", "path": path, "line": line, "kind": kind}


def call(index, method, params):
    if method == "initialize":
        return {
            "protocolVersion": params.get("protocolVersion", "2025-06-18"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "glyphwire-symbols", "version": VERSION},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {
            "tools": [
                {
                    "name": NAME,
                    "description": "Find an exact top-level Python class or function name in the configured startup snapshot. Returns a location, missing or ambiguous. Reload after edits.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "minLength": 1, "maxLength": 512}
                        },
                        "required": ["name"],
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
    if type(args) is not dict or set(args) != {"name"}:
        raise ValueError("expected only a symbol name")
    return {"content": [{"type": "text", "text": dump(find(index, args["name"]))}]}


def serve(index):
    stream = sys.stdin.buffer
    while line := stream.readline(MAX_BYTES + 1):
        if len(line) > MAX_BYTES:
            raise ValueError("oversize message")
        reply = {"jsonrpc": "2.0", "id": None}
        try:
            msg = load(line.decode())
            if (
                type(msg) is not dict
                or msg.get("jsonrpc") != "2.0"
                or type(msg.get("method")) is not str
            ):
                raise ValueError("invalid frame")
            if "id" not in msg:
                continue
            if type(msg["id"]) not in (str, int) or len(str(msg["id"])) > 256:
                raise ValueError("invalid request ID")
            reply["id"] = msg["id"]
            params = msg.get("params", {})
            if type(params) is not dict:
                raise ValueError("invalid parameters")
            reply["result"] = call(index, msg["method"], params)
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Unknown method or tool"}
        except ValueError:
            reply["error"] = {
                "code": -32602,
                "message": "Expected an exact Python identifier and no path",
            }
        print(dump(reply), flush=True)


def run(args):
    index = snapshot(args.root, args.files)
    if args.name is None:
        serve(index)
    else:
        print(dump(find(index, args.name)))
