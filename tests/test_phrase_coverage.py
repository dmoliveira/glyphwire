"""Frozen routing, verification and protocol regressions for the research branch."""

import unittest

from bench.coverage.grammar import TABLE, lookup, route
from bench.coverage.server import TOOL, call
from bench.coverage.study import questions
from bench.coverage.transport import grade
from bench.repeated.compiled import classify

ROW = dict(
    run=12,
    attempt=3,
    response=dict(
        total_count=1,
        jobs=[dict(id=97, run_id=12, run_attempt=3, status="completed", conclusion="failure")],
    ),
)
QUESTIONS = (
    "Can you show all failed jobs?",
    "Give the canceled job IDs.",
    "List failed jobs today.",
    "Do not show successful jobs.",
)


class Coverage(unittest.TestCase):
    def test_entire_compiled_language(self):
        self.assertEqual(len(TABLE), 1932)
        for text, state in TABLE.items():
            self.assertEqual(lookup(" " + text.upper() + "? "), state)
            self.assertIn(classify(text), (state, None))
            self.assertIsNone(lookup(text + " and retry"))
            self.assertIsNone(lookup("do not " + text))
        for text in (
            "",
            "?",
            "show failed jobs? .",
            "show failed jobs\n",
            None,
            False,
            "Which jobs hit their time limit?",
        ):
            self.assertIsNone(lookup(text))

    def test_frozen_coverage(self):
        report, rows = questions()
        self.assertEqual(len(rows), 225)
        self.assertEqual([r["compiled"] for r in report["positive"].values()], [65, 50, 0])
        self.assertEqual(sum(report["negative"].values()), 1400)

    def test_scoped_delivery(self):
        batch = route(ROW, QUESTIONS)
        self.assertEqual(batch.vector, "FCHH")
        self.assertEqual(
            batch.verify(batch.vector, QUESTIONS, ROW["response"]), [[97], [], None, None]
        )
        with self.assertRaises(ValueError):
            batch.verify("FFHH", QUESTIONS, ROW["response"])
        with self.assertRaises(ValueError):
            batch.verify(batch.vector, QUESTIONS[::-1], ROW["response"])
        with self.assertRaises(ValueError):
            batch.verify(batch.vector, QUESTIONS, dict(total_count=0, jobs=[]))
        self.assertEqual(route(ROW | dict(run=2), QUESTIONS).vector, "HHHH")
        for qs in ((), QUESTIONS * 3, ("a" * 1025,), (True,), None):
            with self.assertRaises(ValueError):
                route(ROW, qs)

    def test_public_fixture(self):
        def rpc(**args):
            params = {"name": TOOL, "arguments": args}
            return call([(ROW, QUESTIONS)], "tools/call", params)["content"][0]["text"]

        self.assertEqual(rpc(batch=0), "[[97],[],null,null]")
        self.assertEqual([rpc(batch=0, slot=i) for i in range(4)], ["[97]", "[]", "null", "null"])
        for args in (
            {},
            {"batch": True},
            {"batch": -1},
            {"batch": 1},
            {"batch": 0, "slot": 4},
            {"batch": 0, "slot": False},
            {"batch": 0, "question": "Retry"},
        ):
            with self.assertRaises(ValueError):
                rpc(**args)

    def test_grade_uses_real_ids_and_exact_order(self):
        task = (
            "test",
            ROW,
            list(zip(QUESTIONS, ("failure", "cancelled", "hold", "hold"), strict=True)),
        )
        self.assertEqual(grade(task, ["[[97],[],null,null]"], "batch"), ("test", 2))
        with self.assertRaises(ValueError):
            grade(task, ["[[],[97],null,null]"], "batch")
