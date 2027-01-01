"""Only recognize a complete, bounded operator proposal for this exact task."""

import unittest

from bench.finish_line.spellings import dictionary, recognize, review
from bench.finish_line.study import TASKS, Workspace


class Spellings(unittest.TestCase):
    task = "_factor+lookup"
    valid = '[["_factor",37,"==","!="],["lookup",43,"!=","=="]]'

    def test_three_spellings(self):
        for s in (
            self.valid,
            self.valid.replace('"', "'"),
            '[[_factor,37,"==","!="],[lookup,43,"!=","=="]]',
            self.valid.replace(",", ",  "),
            self.valid.replace("_", r"\u005f"),
        ):
            self.assertEqual(recognize(self.task, s), self.valid)

    def test_reject_partial_ambiguous_or_wrong(self):
        for item in (
            None,
            3,
            [],
            self.valid + " trailing",
            self.valid + "\n[]",
            self.valid.replace("37", "true"),
            self.valid.replace("37", "37.0"),
            self.valid.replace('"lookup"', '"not_a_function"'),
            self.valid.replace("43", "44"),
            self.valid.replace('"lookup"', '"_factor"'),
            self.valid.replace("!=", "and"),
            self.valid.replace("lookup", "look up"),
            self.valid.replace('"lookup"', '"LOOKUP"'),
            " " * 2049 + self.valid,
        ):
            self.assertIsNone(recognize(self.task, item))
        self.assertIsNone(recognize("_columns", self.valid))

    def test_no_authority(self):
        ws = Workspace(dict(arm="both"), TASKS[self.task])
        self.assertEqual(ws.grade(recognize(self.task, self.valid))["status"], "invalid")
        ws = Workspace(dict(arm="both"), TASKS[self.task])
        ws.read("_factor,lookup")
        wrong = self.valid.replace('43,"!=","=="', '43,"!=",">="')
        self.assertIsNotNone(recognize(self.task, wrong))
        self.assertFalse(ws.grade(recognize(self.task, wrong))["passed"])

    def test_every_word_bound(self):
        self.assertEqual(sum(len(dictionary(k)) for k in TASKS), 9360)
        result = review()
        self.assertEqual((result["unchanged"], result["observations"]), (96, 98))
        self.assertTrue(all(r["grade"]["exact"] for r in result["recovered"]))
