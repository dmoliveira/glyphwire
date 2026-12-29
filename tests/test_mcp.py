import io
import json
import subprocess
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from glyphwire import expand_compact
from glyphwire._json import MAX_BYTES, dump
from glyphwire.mcp import Bridge, _lazy_counter, _pump, policies

ROOT = Path(__file__).resolve().parents[1]
DATA = dump([{"test_id": n, "worker_name": "mac", "is_passing": True} for n in range(18)])
BLOCK = {"type": "text", "text": DATA}


def frame(**parts):
    return (dump({"jsonrpc": "2.0", **parts}) + "\n").encode()


def request(key=1, name="ci"):
    return frame(id=key, method="tools/call", params={"name": name, "arguments": {}})


def response(key=1, **items):
    return frame(id=key, result={"content": [BLOCK], **items})


def text(raw):
    return json.loads(raw)["result"]["content"][0]["text"]


class TransportTests(unittest.TestCase):
    def test_policy_and_order(self):
        self.assertEqual(
            policies(["ci", "events=jsonl", "lines=log"]),
            {"ci": "json", "events": "jsonl", "lines": "log"},
        )
        for invalid in [["x", "x"], ["=log"], ["x=json="], ["a=secret"]]:
            with self.assertRaises(ValueError):
                policies(invalid)
        bridge = Bridge({"ci": "json"}, len)
        for key, name in [(1, "ci"), ("1", "other"), (2, "ci"), (3, "ciX")]:
            bridge.observe(request(key, name))
        for key in [3, 2, "1", 1]:
            out = bridge.response(response(key))
            if key in (1, 2):
                self.assertLess(len(out), len(response(key)))
                self.assertEqual(expand_compact(text(out), "tree"), DATA)
            else:
                self.assertEqual(out, response(key))
            self.assertEqual(bridge.response(response(key)), response(key))

    def test_only_text_span_changed(self):
        bridge = Bridge({"ci": "json"}, len)
        bridge.observe(request())
        a = b' { "jsonrpc":"2.0","id" : 1, "result" : { "isError" : false, "content" : [ {"type":"text","te\\u0078t":  '
        b = b" } ] } }\r\n"
        raw = a + dump(DATA).encode() + b
        new = bridge.response(raw)
        self.assertNotEqual(new, raw)
        self.assertTrue(new.startswith(a) and new.endswith(b))
        self.assertEqual(expand_compact(text(new), "tree"), DATA)

    def test_server_initiated_and_cancellation(self):
        bridge = Bridge({"ci": "json"}, len)
        bridge.observe(request())
        ping = frame(id=1, method="ping")
        self.assertEqual(bridge.response(ping), ping)
        bridge.observe(frame(id=1, result={}))
        self.assertNotEqual(bridge.response(response()), response())
        bridge.observe(request(2))
        bridge.observe(frame(method="notifications/cancelled", params={"requestId": 2}))
        self.assertEqual(bridge.response(response(2)), response(2))

    def test_unsupported_bodies_never_rewritten(self):
        for packet in [
            response(isError=True),
            response(isError=0),
            response(structuredContent={}),
            response(_meta={"source": "ci"}),
            response(content=[BLOCK, BLOCK]),
            response(content=[{**BLOCK, "annotations": {}}]),
            response(content=[{"type": "image", "text": DATA}]),
            response(content=[{}]),
            response(content=[{"type": "text", "text": "small"}]),
            frame(id=1, error={"code": 123, "message": DATA}),
        ]:
            bridge = Bridge({"ci": "json"}, len)
            bridge.observe(request())
            self.assertEqual(bridge.response(packet), packet)
            self.assertEqual(bridge.response(response()), response())

    def test_ambiguity_disables_rewriting(self):
        for bad in [
            b"invalid",
            b"\xff",
            b'{"jsonrpc":"2.0","id":9,"id":8}',
            b"[]",
            request(True),
            request(1),
        ]:
            bridge = Bridge({"ci": "json"}, len)
            bridge.observe(request())
            bridge.observe(bad)
            self.assertEqual(bridge.response(response()), response())
            bridge.observe(request(2))
            self.assertEqual(bridge.response(response(2)), response(2))

    def test_large_malformed_frame(self):
        packet = b"!" * (MAX_BYTES + 5) + b"\n" + response()
        bridge = Bridge({"ci": "json"}, len)
        bridge.observe(request())
        out = io.BytesIO()
        _pump(io.BytesIO(packet), out, bridge, incoming=False)
        self.assertEqual(out.getvalue(), packet)

    def test_defer_tokenizer_and_fail_open_without_leaking_error(self):
        with (
            patch("glyphwire.mcp.counter", side_effect=RuntimeError("PRIVATE")) as init,
            patch("sys.stderr", new_callable=io.StringIO) as stderr,
        ):
            b = Bridge({"ci": "json"}, _lazy_counter("o200k_base"))
            b.observe(frame(id=0, method="initialize"))
            self.assertEqual(b.response(response(0)), response(0))
            b.observe(request(1, "unrelated"))
            self.assertEqual(b.response(response()), response())
            init.assert_not_called()
            for key in (2, 3):
                b.observe(request(key))
                self.assertEqual(b.response(response(key)), response(key))
            init.assert_called_once()
            self.assertNotIn("PRIVATE", stderr.getvalue())
            self.assertEqual(stderr.getvalue().count("forwarding original data"), 1)

    def test_slow_tokenizer_leaves_first_reply_intact_then_recovers(self):
        gate = threading.Event()

        def slow(_):
            gate.wait(timeout=10)
            return len

        with (
            patch("glyphwire.mcp.counter", side_effect=slow),
            patch("glyphwire.mcp.WARMUP_TIMEOUT", 0.05),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            b = Bridge({"ci": "json"}, _lazy_counter("o200k_base"))
            b.observe(request())
            self.assertEqual(b.response(response()), response())
            gate.set()
            for key in range(2, 102):
                threading.Event().wait(0.01)
                b.observe(request(key))
                result = b.response(response(key))
                if result != response(key):
                    self.assertEqual(expand_compact(text(result), "tree"), DATA)
                    break
            else:
                self.fail("token counter did not recover")

    def test_stop_stuck_server_on_eof(self):
        program = "from glyphwire import mcp; mcp.SHUTDOWN_TIMEOUT=.3; from glyphwire.cli import main; raise SystemExit(main())"
        for server in (
            "import time; time.sleep(120)",
            "import os,time; os.close(1); time.sleep(120)",
        ):
            run = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    program,
                    "mcp",
                    "--tool",
                    "checks",
                    "--",
                    sys.executable,
                    "-c",
                    server,
                ],
                cwd=ROOT,
                input=b"",
                capture_output=True,
                timeout=15,
                check=False,
            )
            self.assertNotEqual(run.returncode, 0)
            self.assertNotIn(b"Traceback", run.stderr)

    def test_process_boundaries(self):
        # Use only the standard library in make test. The optional smoke check uses tiktoken.
        program = "from glyphwire import mcp; mcp.counter=lambda _:len; from glyphwire.cli import main; raise SystemExit(main())"
        cmd = [
            sys.executable,
            "-c",
            program,
            "mcp",
            "--stats",
            "--tool",
            "checks",
            "--",
            sys.executable,
            "examples/mcp_fixture.py",
        ]
        run = subprocess.run(
            cmd,
            cwd=ROOT,
            input=(ROOT / "examples/mcp-session.jsonl").read_bytes(),
            capture_output=True,
            timeout=45,
            check=True,
        )
        responses = run.stdout.splitlines()
        self.assertEqual([json.loads(r)["id"] for r in responses], [1, 2, 3, 4])
        self.assertEqual(expand_compact(text(responses[2]), "tree"), text(responses[3]))
        self.assertEqual(json.loads(run.stderr)["mode"], "tree")
        self.assertNotIn(b"worker_name", run.stderr)
