"""Read-only research fixture. Keys refer to a fixed per-session registry."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from bench.windows.codec import WIDTH, bitmap, choose  # noqa: E402
from glyphwire._json import dump, load  # noqa: E402
from glyphwire._stdio import serve_tool  # noqa: E402

TOOL = "history"
MODES = ("plain", "bytes", "tokens")


def call(context, method, params):
    registry, tokenizer = context
    if method == "initialize":
        return dict(
            protocolVersion=params["protocolVersion"],
            capabilities={"tools": {}},
            serverInfo={"name": TOOL, "version": "1"},
        )
    if method == "ping":
        return {}
    if method == "tools/list":
        schema = dict(
            type="object",
            required=["key", "read"],
            additionalProperties=False,
            properties=dict(
                key={"type": "integer"},
                read={
                    "oneOf": [
                        {"type": "integer", "minimum": 0, "maximum": WIDTH - 1},
                        {"type": "string", "enum": [*MODES, "bitmap"]},
                    ]
                },
            ),
        )
        return {
            "tools": [
                dict(
                    name=TOOL,
                    description="Read a pinned Git history or one step.",
                    inputSchema=schema,
                )
            ]
        }
    if method != "tools/call" or params.get("name") != TOOL:
        raise KeyError("unknown tool")
    args = params.get("arguments")
    if type(args) is not dict or set(args) != {"key", "read"}:
        raise ValueError("invalid arguments")
    key, mode = args["key"], args["read"]
    if type(key) is not int or not 0 <= key < len(registry):
        raise ValueError("unknown key")
    rows = registry[key]
    if type(mode) is int and 0 <= mode < WIDTH:
        text = dump([key, mode, rows[mode]])
    elif mode == "bitmap":
        text = bitmap(key, rows)
    else:
        text = choose(key, rows, mode, tokenizer)
    return {"content": [{"type": "text", "text": text}]}


if __name__ == "__main__":
    import tiktoken

    with Path(sys.argv[1]).open() as stream:
        tasks = [load(line) for line in stream]
    serve_tool((tasks, tiktoken.get_encoding("o200k_base")), call, "Invalid history read")
