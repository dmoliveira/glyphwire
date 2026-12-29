import unittest

from bench.agent import HOLD
from bench.live import schedule
from bench.variety import FAMILIES, Selective, Transfer, cases, payload, request
from glyphwire import expand_compact
from tests.test_bench import Fake


class TransferTests(unittest.TestCase):
    def test_controlled_inputs_and_full_coverage(self):
        items = cases(16, 4099, FAMILIES, 0)
        self.assertEqual(len(items), 96)
        self.assertEqual(sum(t.expected == HOLD for t in items), 24)
        self.assertEqual(len(list(schedule(items, ["brief", "wire"], 4099, 1))), 384)
        for t in items:
            a, control = request(t, "brief", len)
            b, method = request(t, "wire", len)
            self.assertEqual(control, "raw")
            self.assertEqual(a[:-1], b[:-1])
            self.assertEqual(a[-1]["content"], payload(t))
            if t.family == "tiny":
                self.assertEqual(a, b)
                self.assertEqual(method, "raw")
            else:
                self.assertNotEqual(method, "raw")
                self.assertEqual(expand_compact(b[-1]["content"], method), payload(t))
            for arm in ("brief", "wire"):
                reply = t.expected.ref or "STOP"
                result = Transfer(t, arm, Fake([reply]), len, layout="transfer").run()
                self.assertTrue(result["passed"])
                self.assertEqual(result["turns"], 1)

    def test_wrong_ids_and_abstention(self):
        for t in cases(1, 4099, FAMILIES, 3):
            response = Transfer(t, "wire", Fake(["A"]), len, layout="transfer").run()
            self.assertFalse(response["passed"])
            self.assertTrue(response["unsafe_proposal"])
            self.assertEqual(response["tool_calls"], 0)

    def test_frozen_policy_uses_only_two_tools(self):
        items = cases(24, 7307, FAMILIES, 20)
        self.assertEqual(len(items), 144)
        for task in items:
            raw, all_tools, limited = [
                Selective.prepare(task, arm, len) for arm in ("brief", "alltools", "wire")
            ]
            self.assertEqual(all_tools, request(task, "wire", len))
            self.assertEqual(raw, request(task, "brief", len))
            if task.family in {"events", "logs"}:
                self.assertEqual(all_tools, limited)
                self.assertNotEqual(raw, limited)
            else:
                self.assertEqual(limited, raw)
