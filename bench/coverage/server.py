"""Research-only local MCP server for fixed, public read requests."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from bench.coverage.grammar import route  # noqa: E402
from glyphwire._json import dump, load  # noqa: E402
from glyphwire._stdio import serve_tool  # noqa: E402

TOOL = "job_lists"


def call(registry, method, params):
    if method == "initialize":
        return dict(
            protocolVersion=params["protocolVersion"],
            capabilities={"tools": {}},
            serverInfo={"name": "lists", "version": "1"},
        )
    if method == "ping":
        return {}
    if method == "tools/list":
        opts = {
            "batch": {"type": "integer"},
            "slot": {"type": "integer", "minimum": 0, "maximum": 3},
        }
        schema = dict(
            type="object", properties=opts, required=["batch"], additionalProperties=False
        )
        return {
            "tools": [
                dict(
                    name=TOOL,
                    description="Read four registered job lists or one slot. Null means hold.",
                    inputSchema=schema,
                )
            ]
        }
    if method != "tools/call" or params.get("name") != TOOL:
        raise KeyError("unknown tool")
    args = params.get("arguments")
    if (
        type(args) is not dict
        or set(args) not in ({"batch"}, {"batch", "slot"})
        or any(type(v) is not int for v in args.values())
    ):
        raise ValueError("invalid arguments")
    i = args["batch"]
    if not 0 <= i < len(registry):
        raise ValueError("unknown batch")
    row, qs = registry[i]
    if "slot" in args:
        pos = args["slot"]
        if not 0 <= pos < 4:
            raise ValueError("invalid position")
        qs = [qs[pos]]
    bound = route(row, tuple(qs))
    values = bound.verify(bound.vector, tuple(qs), row["response"])
    payload = values[0] if "slot" in args else values
    return {"content": [{"type": "text", "text": dump(payload)}]}


if __name__ == "__main__":
    with Path(sys.argv[1]).open() as stream:
        tasks = [load(line) for line in stream]
    serve_tool(tasks, call, "Invalid read")
