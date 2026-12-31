import unittest
from itertools import combinations
from random import Random
from unittest.mock import patch

from bench.repair.experiment import reduce_rows, rejected
from bench.repair.reduce import reduce_matrix
from bench.repair.report import parse, replay
from bench.repair.study import FORMATS, MODELS, fixtures, schedule
from glyphwire._json import dump, load


class Repairs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = fixtures()

    def test_schedule(self):
        trials = list(schedule(self.cases))
        self.assertEqual(len(trials), 60)
        for model in MODELS:
            pos = {(t["task_id"], t["arm"]): t["pos"] for t in trials if t["model"] == model}
            for a, b in combinations(FORMATS, 2):
                self.assertEqual(sum(pos[k, a] < pos[k, b] for k in self.cases), 5)

    def test_disjoint_and_exact(self):
        for case in self.cases.values():
            self.assertFalse(set(map(dump, case.task.visible)) & set(map(dump, case.task.hidden)))
            self.assertEqual(case.fits(), {case.reference})
            self.assertTrue(replay(case, case.reference)["solved"])
            for choice in case.edits:
                if choice != case.reference:
                    self.assertFalse(replay(case, choice)["solved"])

    def test_no_arbitrary_reply(self):
        c = self.cases["_identifier"]
        for s in (
            '[true,"or"]',
            '[1.0,"or"]',
            '[1,"or",2]',
            '[1,"pass"]',
            "{}",
            '[1,"or"] trailing',
        ):
            self.assertIsNone(parse(c, s))
        self.assertEqual(parse(c, '[1,"or"]'), c.reference)

    def test_all_public_rows(self):
        for c in self.cases.values():
            reduced = load(c.present("witnesses"))["tests"]
            self.assertEqual(reduced, reduce_rows(c.edits, c.rows))
            self.assertTrue(any(dump(a) != dump(b) for _, a, b in reduced))
            self.assertEqual(set(c.edits) - set().union(*rejected(c.edits, reduced)), c.fits())
            self.assertNotIn("/Users/", c.log)


class Matrices(unittest.TestCase):
    def test_incomplete(self):
        for flags in ([True], [True, None], [1, False], ["yes", True]):
            with self.assertRaises(ValueError):
                reduce_matrix(
                    dict(
                        candidates=["x", "y"],
                        tests=[dict(current_pass=False, passes=flags, evidence=0)],
                    )
                )

    def test_hold(self):
        for flags in ([True, True], [False, False]):
            record = dict(
                candidates=["x", "y"], tests=[dict(current_pass=False, passes=flags, evidence=0)]
            )
            self.assertEqual(reduce_matrix(record)["status"], "hold")
            record["tests"][0]["current_pass"] = True
            self.assertEqual(reduce_matrix(record)["reason"], "no failing test")

    def test_minimum_and_bounded_fallback(self):
        rng = Random(773)
        for _ in range(60):
            rows = [
                dict(
                    evidence=["λ" * rng.randrange(10), j],
                    current_pass=bool(j % 3),
                    passes=[bool(rng.randrange(2)) for i in range(4)],
                )
                for j in range(7)
            ]

            def same(group):
                return [all(r["passes"][i] for r in group) for i in range(4)]

            def valid(group, rows=rows):
                return not all(r["current_pass"] for r in group) and same(rows) == same(group)

            best = min(
                len(dump([r["evidence"] for r in group]).encode())
                for n in range(1, 8)
                for group in combinations(rows, n)
                if valid(group)
            )
            for limit in (1, 2048):
                with patch("bench.repair.reduce.MAX_STATES", limit):
                    result = reduce_matrix(dict(candidates=list("ABCD"), tests=rows))
                self.assertTrue(valid([rows[i] for i in result["indices"]]))
                if limit > 1:
                    self.assertEqual(len(dump(result["evidence"]).encode()), best)
                else:
                    self.assertEqual(result["method"], "greedy")
