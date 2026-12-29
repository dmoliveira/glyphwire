"""Local checks for the installed package. Never print user data or contact a model."""

import json
import math
import subprocess
import tempfile
import threading
import time
import tomllib

from ._json import MAX_BYTES, dump
from .compact import compact, expand_compact
from .config import dialect, render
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


def verify_exchange(raw, count, *, envelope=False):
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
        if req != requests[-1] and reply.get("result") != call(req, envelope=envelope):
            raise ValueError("fixture control changed")
    original, filtered = [r["result"]["content"][0]["text"] for r in replies[-2:]]
    records = json.loads(original)
    if envelope:
        records = records["checks"]
    before, after = count(original), count(filtered)
    if (
        after >= before
        or expand_compact(filtered, "tree") != original
        or [r["test_id"] for r in records if r["test_status"] == "failed"] != [7]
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


def _demo_command(host):
    """Read back only a freshly generated demonstration entry. Ignore external settings."""
    text = render(host, "glyphwire", None, [], demo=True, startup_wait=60)
    if host in ("codex", "codex-app"):
        spec = tomllib.loads(text)["mcp_servers"]["glyphwire"]
    elif host == "vibe":
        spec = tomllib.loads(text)["mcp_servers"][0]
    elif host == "deepseek":
        spec = json.loads(text)[0]["insert"][0]["config"]
    elif host == "opencode":
        return json.loads(text)["mcp"]["servers"]["glyphwire"]["command"]
    else:
        key = "servers" if host == "vscode" else "mcpServers"
        spec = json.loads(text)[key]["glyphwire"]
        if host == "cline-cli":
            spec = spec["transport"]
    return [spec["command"], *spec["args"]]


def _conversation(child):
    """Keep stdin open through the last reply. EOF starts the bridge's shutdown timer."""
    replies = bytearray()
    for frame in _frames():
        child.stdin.write((dump(frame) + "\n").encode())
        child.stdin.flush()
        if "id" not in frame:
            continue
        block = child.stdout.readline(MAX_BYTES + 1 - len(replies))
        if not block:
            raise BrokenPipeError("demo closed before replying")
        if len(replies) + len(block) > MAX_BYTES or not block.endswith(b"\n"):
            raise ValueError("incomplete or oversized reply")
        replies.extend(block)
    child.stdin.close()
    if child.stdout.read(1):
        raise ValueError("unexpected extra output")
    return bytes(replies)


def _run_demo(cmd, scratch, timeout=105):
    # A socket selector cannot watch an anonymous pipe on every platform.
    # A single deadline covers the whole exchange, including a stalled read.
    with subprocess.Popen(
        cmd, cwd=scratch, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
    ) as child:
        expired = threading.Event()

        def stop():
            expired.set()
            child.kill()

        timer = threading.Timer(timeout, stop)
        timer.start()
        try:
            response = _conversation(child)
            if child.wait():
                raise subprocess.CalledProcessError(child.returncode, "glyphwire demo")
            return response
        finally:
            timer.cancel()
            timer.join()
            if child.poll() is None:
                child.kill()
            if expired.is_set():
                raise subprocess.TimeoutExpired("glyphwire demo", timeout)


def selftest(count, *, host=None):
    # Give tokenization 60 seconds in the diagnostic, independently of client defaults.
    name = dialect(host) if host is not None else "generic"
    cmd = _demo_command(name)
    with tempfile.TemporaryDirectory(prefix="gw-sample-") as scratch:
        raw = _run_demo(cmd, scratch)
    result = verify_exchange(raw, count, envelope=name == "gemini")
    if host is not None:
        result.update(config_host=name, client_launched=False)
    return result
