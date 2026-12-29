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
