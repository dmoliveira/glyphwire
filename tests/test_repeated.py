"""Regression coverage for research-only batching and read boundaries."""

import unittest

from bench.repeated.compiled import bind, classify
from bench.repeated.shared import shared
from bench.repeated.study import dispatch, trial

PAGE = dict(
    total_count=1,
    jobs=[dict(id=31, run_id=9, run_attempt=2, status="completed", conclusion="failure")],
)
SOURCE = dict(run=9, attempt=2, response=PAGE)
QUERIES = (
    "Which jobs failed?",
    "Which jobs passed?",
    "Which jobs hit their time limit?",
    "Which jobs failed? Retry them.",
)


class TestRepeated(unittest.TestCase):
    def test_empty_is_distinct_from_hold(self):
        batch = bind(SOURCE, QUERIES)
        self.assertEqual(batch.vector, "FSHH")
        self.assertEqual(batch.verify("FSHH", QUERIES, PAGE), [[31], [], None, None])
        self.assertEqual(bind(SOURCE | dict(attempt=1), QUERIES).vector, "HHHH")
        self.assertIsNone(classify("Which job IDs failed or passed?"))

    def test_must_keep_scope_and_order(self):
        batch = bind(SOURCE, QUERIES)
        for q in (QUERIES[::-1], ("List jobs that failed.", *QUERIES[1:])):
            with self.assertRaises(ValueError):
                batch.verify(batch.vector, q, PAGE)
        for value in ("FSHH ", "F SHH", "FFHH", "FSH", None):
            with self.assertRaises(ValueError):
                batch.verify(value, QUERIES, PAGE)
        for edit in (dict(id=7), dict(run_attempt=3), dict(run_id=5), dict(conclusion="success")):
            with self.assertRaises(ValueError):
                batch.verify(batch.vector, QUERIES, PAGE | dict(jobs=[PAGE["jobs"][0] | edit]))

    def test_input_bounds(self):
        for q in ((), QUERIES * 3, ("x" * 1025,), ("which jobs failed?", None), list(QUERIES)):
            with self.assertRaises(ValueError):
                bind(SOURCE, q)

    def test_shared_snapshot_rechecks_job_metadata_and_preserves_repeated_answers(self):
        questions = ("Which jobs failed?",) * 2
        batch = shared(SOURCE, questions)
        ids = batch.verify("FF", questions, PAGE)
        ids[0].clear()
        self.assertEqual(ids[1], [31])
        for change in (
            dict(run_id=10),
            dict(id=True),
            dict(run_attempt=1),
            dict(conclusion="success"),
            dict(status="pending"),
        ):
            with self.assertRaises(ValueError):
                batch.verify("FF", questions, PAGE | dict(jobs=[PAGE["jobs"][0] | change]))
        with self.assertRaises(ValueError):
            batch.verify("FF", questions, PAGE | dict(total_count=3))

    def test_incomplete_batch_has_no_partial_results(self):
        for value, stop in (
            ("F S H H", False),
            ("F S H", True),
            ("F S X H", True),
            ("F S H H ", True),
        ):
            choices, trace = dispatch(
                QUERIES, "letters", lambda m, g, v=value, s=stop: dict(value=v, stop=s)
            )
            self.assertTrue(trace[0]["invalid"])
            self.assertEqual(choices, [None] * 4)

    def test_model_cannot_broaden_release(self):
        items = list(
            zip(
                ("known", "known", "unseen", "other"),
                QUERIES,
                ("failure", "success", "timed_out", "hold"),
                strict=True,
            )
        )
        row = trial(
            0,
            0,
            "letters",
            ("demo", SOURCE, items),
            lambda m, g: dict(value="F F T F", stop=True, prompt=1, completion=1),
        )
        self.assertFalse(row["passed"])
        self.assertTrue(row["unsafe_proposal"])
        self.assertEqual(row["delivered"], [True, False, False, False])
