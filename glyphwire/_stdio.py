"""Bounded JSON-RPC frames for local, read-only snapshot tools."""

import sys

from ._json import MAX_BYTES, dump, load


def serve_tool(index, call, invalid):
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
                "message": invalid,
            }
        print(dump(reply), flush=True)
