"""Local read service used only with the benchmark producer, without any language model."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glyphwire import ReadContract  # noqa: E402
from glyphwire._json import dump  # noqa: E402
from glyphwire._stdio import serve_tool  # noqa: E402


def call(samples, method, params):
    if method == "initialize":
        return dict(
            protocolVersion=params["protocolVersion"],
            capabilities={"tools": {}},
            serverInfo={"name": "tables", "version": "1"},
        )
    if method == "ping":
        return {}
    if method == "tools/list":
        return {
            "tools": [
                {
                    "name": "entries",
                    "description": "Read a synthetic table.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {"sample": {"type": "string"}, "where": {"type": "object"}},
                        "required": ["sample", "where"],
                        "additionalProperties": False,
                    },
                }
            ]
        }
    if method != "tools/call" or params.get("name") != "entries":
        raise KeyError("unknown method or tool")
    args = params.get("arguments")
    if (
        type(args) is not dict
        or set(args) != {"sample", "where"}
        or type(args["sample"]) is not str
    ):
        raise ValueError("expected a fixed question")
    contract, table, receipt = samples[args["sample"]]
    result = contract.verify(table | {"query": {"select": "id", "where": args["where"]}}, receipt)
    return {"content": [{"type": "text", "text": dump(result)}]}


if __name__ == "__main__":
    # One trusted fixture file contains independent, individually bounded snapshots.
    rows = json.loads(Path(sys.argv[1]).read_text())
    registry = {
        k: (ReadContract(plan), table, receipt) for k, (plan, table, receipt) in rows.items()
    }
    serve_tool(registry, call, "Unknown benchmark read")
