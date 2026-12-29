import json
import unittest

from glyphwire._json import dump
from glyphwire.compact import compact
from glyphwire.diagnostics import _frames, measure, verify_exchange
from glyphwire.fixture import call


class DiagnosticsTests(unittest.TestCase):
    def test_measure_no_payload(self):
        rows = [{"key_name": n, "private_value": "keep private"} for n in range(12)]
        raw = dump(rows).encode()
        info = measure(raw, len, encoding="bytes", format="json", repeat=9)
        self.assertNotIn("private", dump(info))
        self.assertEqual(info["before"], len(raw))
        self.assertEqual(info["saved"], info["before"] - info["after"])
        self.assertGreater(info["saved"], 0)
        self.assertGreaterEqual(info["p95_ms"], info["p50_ms"])
        self.assertEqual(info["model_calls"], 0)
        for sample in (b"", b"{}", b"malformed"):
            self.assertEqual(measure(sample, len, encoding="bytes", format="json")["saved"], 0)
        for n in (0, 101):
            self.assertRaises(
                ValueError, measure, raw, len, encoding="bytes", format="json", repeat=n
            )

    def test_check_protocol_control_and_recovery(self):
        replies = [
            {"jsonrpc": "2.0", "id": q["id"], "result": call(q)} for q in _frames() if "id" in q
        ]

        def encode():
            return "\n".join(map(dump, replies)).encode()

        self.assertRaises(ValueError, verify_exchange, encode(), len)
        sample = replies[-1]["result"]["content"][0]
        sample["text"] = compact(sample["text"], len).text
        report = verify_exchange(encode(), len)
        self.assertEqual(report["failed_test_id"], 7)
        self.assertTrue(report["restored"])
        self.assertLess(report["after"], report["before"])
        self.assertRaises(ValueError, verify_exchange, encode().splitlines()[0], len)
        replies[1]["id"] = -1
        self.assertRaises(ValueError, verify_exchange, encode(), len)
        replies[1]["id"] = 2
        control = replies[-2]["result"]["content"][0]
        changed = json.loads(control["text"])
        changed[0]["test_status"] = "failed"
        control["text"] = dump(changed)
        self.assertRaises(ValueError, verify_exchange, encode(), len)

    def test_generated_configuration_roundtrips(self):
        from glyphwire.config import HOSTS
        from glyphwire.diagnostics import _demo_command

        base = _demo_command("generic")
        self.assertEqual(base[base.index("--startup-wait") + 1], "60")
        for host in HOSTS:
            with self.subTest(host=host):
                self.assertEqual(
                    _demo_command(host), base + (["--object"] if host == "gemini" else [])
                )
        with self.assertRaises(ValueError):
            _demo_command("user-provided-command")

    def test_object_control_cannot_be_swapped_for_array(self):
        replies = [
            {"jsonrpc": "2.0", "id": q["id"], "result": call(q, envelope=True)}
            for q in _frames()
            if "id" in q
        ]
        sample = replies[-1]["result"]["content"][0]
        sample["text"] = compact(sample["text"], len).text
        raw = "\n".join(map(dump, replies)).encode()
        self.assertEqual(verify_exchange(raw, len, envelope=True)["failed_test_id"], 7)
        with self.assertRaises(ValueError):
            verify_exchange(raw, len)

    def test_demo_keeps_input_open_through_the_final_reply(self):
        from types import SimpleNamespace

        from glyphwire.diagnostics import _conversation

        class Pipe:
            closed = False
            messages = []
            replied = []

            def write(self, data):
                self.messages.append(json.loads(data))

            def flush(self):
                pass

            def close(self):
                self.closed = True

            def readline(self, limit):
                if self.closed or len(self.messages) not in (1, 3, 4, 5, 6):
                    raise AssertionError("request or shutdown arrived before a reply")
                self.replied.append(self.messages[-1]["id"])
                return b"{}\n"

            def read(self, size):
                if not self.closed or size != 1:
                    raise AssertionError("missing clean shutdown")
                return b""

        channel = Pipe()
        self.assertEqual(_conversation(SimpleNamespace(stdin=channel, stdout=channel)), b"{}\n" * 5)
        self.assertEqual(channel.replied, [0, 2, 3, 4, 5])

    def test_demo_rejects_truncation_excess_and_trailing_data(self):
        from io import BytesIO
        from types import SimpleNamespace

        from glyphwire._json import MAX_BYTES
        from glyphwire.diagnostics import _conversation

        for value in [b"{", b"x" * MAX_BYTES + b"\n", b"{}\n" * 6]:
            with self.assertRaises(ValueError):
                _conversation(SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(value)))
        with self.assertRaises(BrokenPipeError):
            _conversation(SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(b"")))

    def test_demo_deadline_covers_a_blocked_pipe(self):
        import subprocess
        import sys

        from glyphwire.diagnostics import _run_demo

        with self.assertRaises(subprocess.TimeoutExpired):
            _run_demo(
                [sys.executable, "-I", "-S", "-c", "import sys; sys.stdin.read()"],
                None,
                timeout=0.25,
            )
