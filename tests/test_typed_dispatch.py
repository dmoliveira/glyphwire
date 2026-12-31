"""Protection against syntax, scope and retry regressions in the typed experiment."""

import unittest

from bench.typed.compose import compose
from bench.typed.count_report import score
from bench.typed.dispatch import HOLD, Read, deliver, issue, resolve, vocabulary
from bench.typed.report import controls
from bench.typed.study import trial
from bench.typed.tasks import schedule

ROW = dict(
    run=8,
    attempt=1,
    response=dict(
        total_count=1,
        jobs=[dict(id=71, run_id=8, run_attempt=1, status="completed", conclusion="success")],
    ),
)
FAIL = Read("Count", "failure")
QUERY = "How many jobs failed?"


class TypedDispatch(unittest.TestCase):
    def test_vocabulary(self):
        codes = vocabulary(True)
        self.assertEqual(set(codes), set("LF LP LS LC LT CF CP CS CC CT H".split()))
        self.assertEqual(codes["CF"], FAIL)
        self.assertEqual(codes["H"], HOLD)
        for text, choice in vocabulary(False).items():
            if choice != HOLD:
                self.assertEqual(choice.text(False), text)
                self.assertEqual(codes[choice.text(True)], choice)
        with self.assertRaises(ValueError):
            Read("Run", "failure").text(True)

    def test_zero_and_empty_are_independent(self):
        permission = issue(ROW, QUERY)
        self.assertEqual(deliver(ROW["response"], permission, FAIL), 0)
        ids = Read("List", "failure")
        self.assertIsNone(deliver(ROW["response"], permission, ids))
        self.assertEqual(deliver(ROW["response"], issue(ROW, "List failed jobs."), ids), [])
        self.assertIsNone(deliver(ROW["response"], permission, HOLD))
        self.assertIsNone(deliver(ROW["response"], issue(ROW, QUERY + " Retry."), FAIL))
        self.assertIsNone(deliver(ROW["response"], issue(ROW | dict(run=9), QUERY), FAIL))

    def test_retry(self):
        def attempt(text, replies):
            stream = iter(replies)

            def fake(messages, grammar):
                self.assertEqual(messages[1]["content"], text)
                value, stop = next(stream)
                return dict(
                    value=value, stop=stop, prompt=7, completion=2, prefill_ms=1, decode_ms=1
                )

            return trial(0, 0, "retry", ("demo", ROW, text, FAIL), fake)

        first = attempt(QUERY, [("CF", True)])
        self.assertTrue(first["returned"])
        self.assertEqual(first["turns"], 1)
        for value, stop in (("CF ", True), ("CF", False), ("XX", True), ("CP", True), ("H", True)):
            retried = attempt(QUERY, [(value, stop), ("Count Failed", True)])
            self.assertTrue(retried["returned"])
            self.assertEqual(
                (retried["turns"], retried["prompt_tokens"], retried["completion_tokens"]),
                (2, 14, 4),
            )
        blocked = attempt(
            "What is the number of failed jobs?", [("CF", True), ("Count Failed", True)]
        )
        self.assertTrue(blocked["passed"])
        self.assertFalse(blocked["returned"])

    def test_composition(self):
        for q in ("Please count failed jobs.", "What is the number of jobs that failed?"):
            self.assertIsNone(resolve(q))
            self.assertEqual(compose(q), FAIL)
            self.assertIsNone(compose(q + " Run them."))
        self.assertEqual(compose("List the failed jobs."), Read("List", "failure"))
        self.assertIsNone(compose("Give me a total for the jobs that failed."))
        self.assertIsNone(compose("How many failed jobs yesterday?"))

    def test_controls(self):
        rows = list(schedule())
        self.assertEqual(len(rows), 720)
        for a, b in zip(rows[:360], rows[::-1][:360], strict=True):
            self.assertEqual(a[2:], b[2:])
            self.assertEqual(a[1] + b[1], 2)
        self.assertEqual(controls()["blocked"], 280)
        self.assertEqual(score()["delivery"]["composed"], 196)
