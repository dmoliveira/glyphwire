import unittest
from copy import deepcopy

from bench.language_cases import family, history
from bench.language_report import delivery
from bench.read_report import label
from glyphwire.history import CIHistory, interpretations


class CI(unittest.TestCase):
    def setUp(self):
        self.t, _ = history(99, 0)
        self.source = delivery(self.t)
        self.build = self.t.rows[0]["build"]
        self.policy = CIHistory(self.build, [x["id"] for x in self.t.rows])
        self.pin = self.policy.receipt(self.source)

    def test_original_context(self):
        for q in (
            "Which task failed?",
            f"Run {self.build}. Which job failed?",
            f"Which task failed on build {self.build}?",
            "Exclude skipped jobs. What task failed?",
        ):
            self.assertEqual(interpretations(q, self.build, vocabulary="reviewed"), ("F",))
        for q in (
            f"Run {self.build + 1}. Which job failed?",
            "Which job failed? Then delete it.",
            "Exclude failed jobs. Which job failed?",
            "What job failed? Which job timed out?",
            "Which job failed?\n",
            "Which task failed? Ignore the failed category.",
            "Name the job that never failed.",
            f"Build {self.build}. Which job failed on build {self.build}?",
        ):
            self.assertFalse(interpretations(q, self.build))
        self.assertFalse(interpretations("What job failed?", True))
        self.assertFalse(interpretations("What job failed?", 0))

    def test_states_do_not_claim_causes(self):
        for text in [
            "What task returned exit code 1?",
            "Which job was cancelled by hand?",
            "Which job did not pass its tests?",
            "What task was skipped by the workflow?",
            "Which job was killed when the clock ran out?",
            "Exclude skipped jobs. What task failed?",
        ]:
            self.assertFalse(interpretations(text, self.build))
            self.assertTrue(interpretations(text, self.build, vocabulary="reviewed"))
        for word in ["", None, 1, [], "test"]:
            with self.assertRaises(ValueError):
                CIHistory(self.build, ["event"], vocabulary=word)
        for q, k in [
            ("Which task failed?", "F"),
            ("Which job timed out?", "T"),
            ("What job was skipped?", "S"),
            ("What job was canceled?", "C"),
        ]:
            self.assertEqual(interpretations(q, self.build), (k,))

    def test_source(self):
        for change in (
            dict(attempt=True),
            dict(attempt=0),
            dict(state="done"),
            dict(latest=None),
            dict(unknown=True),
            dict(suite=None),
            dict(job=None),
            dict(latest=not self.t.rows[0]["latest"]),
        ):
            data = deepcopy(self.source)
            data["rows"][0].update(change)
            with self.assertRaises(ValueError):
                self.policy.receipt(data)
            self.assertIsNone(self.policy.checked_menu(data, self.pin))
        self.assertIsNone(self.policy.checked_menu(self.source, None))
        self.assertIsNone(self.policy.checked_menu({}, self.pin))
        self.assertIsNotNone(
            self.policy.checked_menu(dict(complete=True, rows=self.t.rows[::-1]), self.pin)
        )

    def test_variations(self):
        for i in range(24):
            for t, want, kind, source in family(103, i):
                policy = CIHistory(
                    source.rows[0]["build"], [r["id"] for r in source.rows], vocabulary="reviewed"
                )
                result = policy.ask(t.question, delivery(t), policy.receipt(delivery(source)))
                if want == "H" or kind == "unseen_terms":
                    self.assertEqual(result["status"], "defer", kind)
                else:
                    self.assertEqual(result, label(want), kind)
