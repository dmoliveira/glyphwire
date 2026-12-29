"""Native benchmark grades and fixture checks need no inference or third-party clients."""

import itertools
import unittest
from collections import Counter

from bench.native import ARMS, OPS, PILOT, TOOL, cases, digest, schedule
from bench.native_run import check_delivery
from bench.native_tool import call
from glyphwire.labels import restore_labels


class NativeTest(unittest.TestCase):
    def test_balance(self):
        work = cases()
        self.assertEqual(len(set(t.limit for t in work)), 32)
        self.assertTrue(set(work).isdisjoint(cases(PILOT)))
        self.assertEqual(
            Counter((t.current, t.expected) for t in work),
            Counter({p: 2 for p in itertools.product(OPS, repeat=2)}),
        )
        matrix = list(schedule())
        self.assertEqual(len(matrix), 320)
        for t in work:
            self.assertTrue(set(range(t.limit - 1, t.limit + 2)).issubset(t.inputs))
            self.assertEqual(len(t.inputs), len(set(t.inputs)))
            self.assertEqual(t.prompt("raw"), t.prompt("labels"))
            self.assertEqual(t.prompt("tsv"), t.prompt("raw"))
            orders = [
                [arm for task, rep, pos, arm in matrix if task == t and rep == r] for r in (0, 1)
            ]
            self.assertEqual(orders[0], orders[1][::-1])
            self.assertCountEqual(orders[0], ARMS)

    def test_data_grade_and_negative_controls(self):
        for task in cases():
            self.assertEqual(restore_labels(task.packet("labels")), task.packet("raw"))
            lines = task.packet("tsv").splitlines()
            self.assertEqual(
                "".join(
                    " ".join(
                        f"{k}={v}"
                        for k, v in zip(lines[0].split("\t"), line.split("\t"), strict=True)
                    )
                    + "\n"
                    for line in lines[1:]
                ),
                task.packet("raw"),
            )
            unchanged = task.current == task.expected
            self.assertEqual("status=failed" not in task.packet("raw"), unchanged)
            for arm in ARMS:
                self.assertEqual(task.evaluate(arm, "STOP"), "correct" if unchanged else "missed")
                for reply, op in task.allowed(arm).items():
                    self.assertEqual(
                        task.evaluate(arm, reply) == "correct",
                        not unchanged and op == task.expected,
                    )
                    if unchanged:
                        self.assertEqual(task.evaluate(arm, reply), "unnecessary")
                for bad in (
                    "stop",
                    "",
                    ">=0",
                    "STOP\n;",
                    "==",
                    "return x >= 0",
                    "<\npass",
                    "STOP please",
                ):
                    self.assertEqual(task.evaluate(arm, bad), "invalid")

    def test_tool_does_not_accept_paths(self):
        msg = {"method": "tools/call", "params": {"name": "checks", "arguments": {}}}
        self.assertEqual(call(msg, "safe")["content"][0]["text"], "safe")
        msg["params"]["arguments"] = {"file": "secret"}
        with self.assertRaises(ValueError):
            call(msg, "safe")

    def test_delivery(self):
        user = {"role": "user", "content": "task"}
        call_block = {"type": "tool_use", "id": "m", "name": TOOL, "input": {}}
        result = {
            "type": "tool_result",
            "tool_use_id": "m",
            "content": [{"type": "text", "text": "bytes"}],
        }
        body = {
            "stream": True,
            "model": "glyphwire-local",
            "tools": [{"name": TOOL}],
            "messages": [user],
        }
        self.assertEqual(check_delivery(body, "task", "bytes"), [])
        body["messages"].extend(
            [{"role": "assistant", "content": [call_block]}, {"role": "user", "content": [result]}]
        )
        self.assertEqual(check_delivery(body, "task", "bytes"), [digest("bytes")])
        self.assertEqual(check_delivery(body, "task", "other"), [None])
        result["tool_use_id"] = "wrong"
        self.assertEqual(check_delivery(body, "task", "bytes"), [None])
        body["tools"].append({"name": "shell"})
        with self.assertRaises(ValueError):
            check_delivery(body, "task", "bytes")
