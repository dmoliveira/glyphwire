"""Only for the local study. Recheck one question on a projected public Actions attempt."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from examples.actions_read import answer  # noqa: E402
from glyphwire._json import dump  # noqa: E402
from glyphwire._stdio import serve_tool  # noqa: E402

TOOL = "workflow_jobs"


def call(jobs, method, params):
    if method == "initialize":
        return dict(
            protocolVersion=params["protocolVersion"],
            capabilities={"tools": {}},
            serverInfo={"name": "workflow-reads", "version": "1"},
        )
    if method == "ping":
        return {}
    if method == "tools/list":
        fields = {
            "run": {"type": "integer"},
            "attempt": {"type": "integer"},
            "question": {"type": "string"},
        }
        spec = dict(
            type="object", properties=fields, required=list(fields), additionalProperties=False
        )
        return {
            "tools": [
                dict(
                    name=TOOL,
                    description="Read one approved question on a recorded run.",
                    inputSchema=spec,
                )
            ]
        }
    if method != "tools/call" or params.get("name") != TOOL:
        raise KeyError("unknown tool")
    args = params.get("arguments")
    if (
        type(args) is not dict
        or set(args) != {"run", "attempt", "question"}
        or type(args["question"]) is not str
        or any(type(args[k]) is not int for k in ("run", "attempt"))
    ):
        raise ValueError("invalid scope")
    run, attempt = args["run"], args["attempt"]
    result = answer(run, attempt, jobs[(run, attempt)], args["question"])
    return {"content": [{"type": "text", "text": dump(result)}]}


if __name__ == "__main__":
    import json

    registry = {}
    for line in Path(sys.argv[1]).read_bytes().splitlines():
        row = json.loads(line)
        registry[row["run"], row["attempt"]] = row["response"]
    serve_tool(registry, call, "Unrecognized job request")
