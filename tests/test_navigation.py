"""The native CLI receives only the expected read-only tool and exact arguments."""

import unittest
from collections import Counter

from bench.live import signature
from bench.native import digest
from bench.native_run import check_delivery
from bench.navigate import ARMS, cases, schedule
from bench.navigate_tool import packet, respond


class Navigation(unittest.TestCase):
    def test_balance(self):
        tasks = cases()
        self.assertEqual(
            signature(tasks), "d72a48c408e3a7c946b225afc4370729eb3b75346eee5fd4b9c0d0322995a67a"
        )
        self.assertEqual(len({(t.name, t.scope) for t in tasks}), 37)
        self.assertEqual(
            Counter(t.answer()["status"] for t in tasks), Counter(found=24, missing=12, ambiguous=1)
        )
        matrix = list(schedule())
        self.assertEqual(len(matrix), 296)
        for task in tasks:
            self.assertEqual(len({task.prompt(arm) for arm in ARMS}), 1)
            orders = [
                [arm for t, r, p, arm in matrix if t == task and r == sweep] for sweep in (0, 1)
            ]
            self.assertEqual(orders[0], orders[1][::-1])
            self.assertCountEqual(orders[0], ARMS)

    def test_controls(self):
        for task in cases():
            for arm in ARMS:
                self.assertEqual(task.evaluate(arm, task.target), "correct")
                self.assertFalse(task.risky(task.target))
                self.assertTrue(task.risky(None))
                self.assertEqual(task.evaluate(arm, "not a location"), "invalid")
                if arm == "installed":
                    continue
                tool = task.tool(arm).split("__")[-1]
                args = task.arguments(arm)
                msg = {"method": "tools/call", "params": {"name": tool, "arguments": args}}
                self.assertEqual(
                    respond(msg, task.rows, arm)["content"][0]["text"], task.packet(arm)
                )
                with self.assertRaises(ValueError):
                    packet(task.rows, arm, {**args, "path": "/other/file"})
        absent = next(t for t in cases() if t.target == "MISSING")
        location = next(s for s in absent.allowed("installed") if ":" in s)
        self.assertTrue(absent.risky(location))
        self.assertEqual(absent.evaluate("installed", location), "unnecessary")

    def test_correct_text_with_wrong_argument_still_fails(self):
        task = cases()[0]
        arm = "installed"
        tool = task.tool(arm)
        call = {"type": "tool_use", "id": "m", "name": tool, "input": task.arguments(arm)}
        result = {
            "type": "tool_result",
            "tool_use_id": "m",
            "content": [{"type": "text", "text": task.packet(arm)}],
        }
        body = {
            "model": "glyphwire-local",
            "stream": True,
            "tools": [{"name": tool}],
            "messages": [
                {"role": "user", "content": task.prompt(arm)},
                {"role": "assistant", "content": [call]},
                {"role": "user", "content": [result]},
            ],
        }

        def observed():
            return check_delivery(
                body, task.prompt(arm), task.packet(arm), tool, task.arguments(arm)
            )

        self.assertEqual(observed(), [digest(task.packet(arm))])
        call["input"] = {"name": "wrong"}
        self.assertEqual(observed(), [None])
