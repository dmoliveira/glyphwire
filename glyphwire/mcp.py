"""Transparent stdio transport for a user-configured local MCP server."""

import os
import subprocess
import sys
import threading

from ._json import MAX_BYTES, dump, load
from .compact import FORMATS, compact
from .lookup import checked_table, predicate
from .records import counter
from .request import _members

MCP_FORMATS = (*FORMATS, "lookup")
MAX_PENDING = 1024


def policies(items):
    result = {}
    for item in items:
        name, sep, mode = item.partition("=")
        if not sep:
            mode = "json"
        if not name.strip() or name in result or mode not in MCP_FORMATS:
            raise ValueError("expected one NAME=FORMAT per tool")
        result[name] = mode
    return result


def _member(src, begin, key):
    for k, i, j in _members(src, begin):
        if k == key:
            return i, j
    raise ValueError("missing RPC field")


def _frame(raw):
    text = raw.decode()
    frame = load(text)
    if type(frame) is not dict or frame.get("jsonrpc") != "2.0":
        raise ValueError("not a JSON-RPC object")
    if "id" in frame and type(frame["id"]) not in (int, str):
        raise ValueError("malformed ID")
    return text, frame


class Bridge:
    """Match request IDs within one process, never trusting a tool name from the reply."""

    def __init__(self, tools, count, minimum=8, *, stats=False):
        if not tools or any(mode not in MCP_FORMATS for mode in tools.values()):
            raise ValueError("expected explicit tool policies")
        if type(minimum) is not int or minimum < 0:
            raise ValueError("invalid minimum")
        self._tools = dict(tools)
        self._count = count
        self._minimum = minimum
        self._stats = stats
        self._lock = threading.Lock()
        self._pending = {}
        self._passthrough = False

    def bypass(self):
        # Ambiguous framing disables changes for the rest of this transport.
        with self._lock:
            self._passthrough = True
            self._pending.clear()

    def observe(self, raw):
        """Record only IDs and an eligible format. The input always goes out unchanged."""
        if self._passthrough:
            return
        try:
            _, msg = _frame(raw)
            if "method" not in msg:
                return  # Reply to a server-initiated RPC
            if "id" not in msg:
                if msg["method"] == "notifications/cancelled":
                    params = msg.get("params")
                    if type(params) is dict and type(params.get("requestId")) in (int, str):
                        with self._lock:
                            if params["requestId"] in self._pending:
                                self._pending[params["requestId"]] = None
                return
            rid = msg["id"]
            params = msg.get("params")
            mode = None
            if (
                msg["method"] == "tools/call"
                and type(params) is dict
                and type(params.get("name")) is str
                and "result" not in msg
                and "error" not in msg
            ):
                mode = self._tools.get(params["name"])
                if mode == "lookup":
                    arguments = params.get("arguments")
                    where = arguments.get("where") if type(arguments) is dict else None
                    try:
                        predicate(where)
                        mode = (mode, where)
                    except ValueError:
                        mode = None
            with self._lock:
                if rid in self._pending or len(self._pending) >= MAX_PENDING or len(str(rid)) > 256:
                    raise ValueError("ambiguous request state")
                if not self._passthrough:
                    self._pending[rid] = mode
        except ValueError:
            self.bypass()

    def response(self, raw):
        """Patch one successful text block. Preserve all other bytes including whitespace."""
        if self._passthrough:
            return raw
        try:
            src, msg = _frame(raw)
            if "id" not in msg or "method" in msg:
                return raw
            with self._lock:
                mode = self._pending.pop(msg["id"], None)
            if not mode or set(msg) != {"jsonrpc", "id", "result"}:
                return raw
            result = msg["result"]
            if (
                type(result) is not dict
                or set(result) - {"content", "isError"}
                or result.get("isError", False) is not False
            ):
                return raw
            content = result.get("content")
            if type(content) is not list or len(content) != 1:
                return raw
            block = content[0]
            if (
                type(block) is not dict
                or set(block) != {"type", "text"}
                or block["type"] != "text"
                or type(block["text"]) is not str
            ):
                return raw
            if isinstance(mode, tuple):
                choice = checked_table(block["text"], mode[1], self._count, self._minimum)
            else:
                choice = compact(block["text"], self._count, self._minimum, format=mode)
            if choice.after >= choice.before:
                return raw
            start = 0
            for key in ("result", "content", 0, "text"):
                start, end = _member(src, start, key)
            output = (src[:start] + dump(choice.text) + src[end:]).encode()
            if len(output) > MAX_BYTES or self._passthrough:
                return raw
            if self._stats:
                print(
                    dump({"mode": choice.kind, "before": choice.before, "after": choice.after}),
                    file=sys.stderr,
                    flush=True,
                )
            return output
        except ValueError:
            self.bypass()
            return raw


def _pump(source, dest, bridge, *, incoming):
    while chunk := source.readline(MAX_BYTES + 1):
        if len(chunk) > MAX_BYTES:
            bridge.bypass()
        if incoming:
            bridge.observe(chunk)
            outgoing = chunk
        else:
            outgoing = bridge.response(chunk)
        dest.write(outgoing)
        dest.flush()


def run(args):
    argv = args.server
    if len(argv) < 2 or argv[0] != "--":
        raise ValueError("provide the existing server executable after --")
    tools = policies(args.tool)
    count = counter(args.encoding)
    bridge = Bridge(tools, count, args.minimum, stats=args.stats)
    # Only the operator's argv can select the child, never a request or an LLM reply.
    with subprocess.Popen(
        argv[1:], stdin=subprocess.PIPE, stdout=subprocess.PIPE, shell=False
    ) as proc:

        def forward():
            try:
                with os.fdopen(os.dup(sys.stdin.fileno()), "rb") as source:
                    _pump(source, proc.stdin, bridge, incoming=True)
            except BrokenPipeError:
                pass
            finally:
                try:
                    proc.stdin.close()
                except BrokenPipeError:
                    pass

        thread = threading.Thread(target=forward, daemon=True)
        thread.start()
        try:
            _pump(proc.stdout, sys.stdout.buffer, bridge, incoming=False)
            return proc.wait()
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
