"""Larger test-only sibling of the installed MCP demo. No file or network access."""

import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glyphwire.fixture import call


def batch():
    return json.dumps(
        [
            {
                "test_id": i,
                "worker_name": f"builder-{i % 4}",
                "test_status": "failed" if i == 7 else "passed",
            }
            for i in range(128)
        ],
        separators=(",", ":"),
    )


def main():
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        reply = {"jsonrpc": "2.0", "id": msg["id"]}
        try:
            data = call(msg)
            if msg["method"] == "tools/list":
                for tool in data["tools"]:
                    tool["description"] = "Return 128 synthetic CI records."
            if msg["method"] == "tools/call":
                text = batch()
                data["content"][0]["text"] = (
                    '{"checks":' + text + "}" if sys.argv[1:] == ["--object"] else text
                )
            reply["result"] = data
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Unknown method"}
        print(json.dumps(reply, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
