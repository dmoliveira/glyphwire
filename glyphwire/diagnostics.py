"""Local checks for the installed package. Never print user data or contact a model."""

import json
import math
import subprocess
import tempfile
import time

from ._json import MAX_BYTES, dump
from .compact import compact, expand_compact
from .config import render
from .fixture import call


def measure(raw, count, *, encoding, format, minimum=8, repeat=5):
    """Report isolated, warm conversion cost. Include the round-trip check."""
    if not 1 <= repeat <= 100:
        raise ValueError("repeat must be in 1..100")
    data = raw.decode()
    # Warm the selected tokenizer, including any lazy or cached data load.
    count("warm up")
    durations = []
    for _ in range(repeat):
        start = time.perf_counter_ns()
        result = compact(data, count, minimum, format=format)
        durations.append((time.perf_counter_ns() - start) / 1e6)
    durations.sort()
    return {
        "format": format,
        "encoding": encoding,
        "mode": result.kind,
        "before": result.before,
        "after": result.after,
        "saved": result.before - result.after,
        "saved_percent": round(100 * (result.before - result.after) / result.before, 2)
        if result.before
        else 0,
        "repeats": repeat,
        "p50_ms": round(durations[math.ceil(repeat * 0.50) - 1], 4),
        "p95_ms": round(durations[math.ceil(repeat * 0.95) - 1], 4),
        "model_calls": 0,
    }


def _frames():
    methods = [
        (
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "glyphwire-test", "version": "1"},
            },
        ),
        ("notifications/initialized", {}),
        ("ping", {}),
        ("tools/list", {}),
        ("tools/call", {"name": "original", "arguments": {}}),
        ("tools/call", {"name": "checks", "arguments": {}}),
    ]
    for number, (method, params) in enumerate(methods):
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        if not method.startswith("notifications/"):
            msg["id"] = number
        yield msg


def verify_exchange(raw, count):
    """Check the control bytes and restore the modified result independently."""
    if len(raw) > MAX_BYTES:
        raise ValueError("unexpected fixture size")
    requests = [q for q in _frames() if "id" in q]
    replies = [json.loads(r) for r in raw.splitlines()]
    if len(replies) != len(requests):
        raise ValueError("missing demo replies")
    for req, reply in zip(requests, replies, strict=True):
        if type(reply) is not dict or reply.get("id") != req["id"] or reply.get("jsonrpc") != "2.0":
            raise ValueError("fixture request mismatch")
        if req != requests[-1] and reply.get("result") != call(req):
            raise ValueError("fixture control changed")
    original, filtered = [r["result"]["content"][0]["text"] for r in replies[-2:]]
    before, after = count(original), count(filtered)
    if (
        after >= before
        or expand_compact(filtered, "tree") != original
        or [r["test_id"] for r in json.loads(original) if r["test_status"] == "failed"] != [7]
    ):
        raise ValueError("fixture failed to shrink or restore")
    return {
        "status": "pass",
        "transport": "stdio",
        "encoding": "o200k_base",
        "before": before,
        "after": after,
        "failed_test_id": 7,
        "restored": True,
        "model_calls": 0,
    }


def selftest(count):
    spec = json.loads(render("generic", "glyphwire", None, [], demo=True))["mcpServers"][
        "glyphwire"
    ]
    cmd = [spec["command"], *spec["args"]]
    # Give the first tokenizer load extra time on a crowded machine. Do not
    # change the command sent to the fixture, or the default client timeout.
    pos = cmd.index("--")
    cmd[pos:pos] = ["--startup-wait", "60"]
    request = "".join(dump(r) + "\n" for r in _frames()).encode()
    with tempfile.TemporaryDirectory(prefix="gw-sample-") as scratch:
        response = subprocess.run(
            cmd, input=request, cwd=scratch, capture_output=True, timeout=105, check=True
        )
    return verify_exchange(response.stdout, count)
