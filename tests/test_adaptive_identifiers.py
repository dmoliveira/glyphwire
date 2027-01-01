import json
import unittest
from unittest.mock import patch

from bench.vocabulary.codec import choose, grouped, render
from bench.vocabulary.study import OUT, exact, schedule
from bench.vocabulary.sweep import restore, select


class Vocabulary(unittest.TestCase):
    def test_schedule(self):
        plans = list(schedule())
        self.assertEqual(len(plans), 48)
        self.assertEqual(len({tuple(p.values()) for p in plans}), 48)
        for i in range(0, 48, 3):
            self.assertEqual(len({(p["task"], p["model"]) for p in plans[i : i + 3]}), 1)

    def test_json(self):
        data = {"expected": [1, 2, 3]}
        self.assertTrue(exact(" [1,2,3] ", data))
        for s in ("[true,2,3]", "[1,2,3,4]", "[1,3,2]", "[1.0,2,3]", "1,2,3"):
            self.assertFalse(exact(s, data))

    def test_ambiguous_names(self):
        targets = ["A", "long_function_name_with_a_suffix"]
        rows = [[i, targets[i % 2], 0] for i in range(1, 33)]
        with patch("bench.vocabulary.codec.costs", side_effect=lambda s: (len(s), len(s))):
            mapping = choose(targets, rows)
            self.assertTrue(mapping)
            self.assertFalse(set(targets) & set(mapping.values()))
            self.assertEqual(choose(targets, rows[:2]), {})
        for text in (
            render(targets, rows, mapping),
            grouped(targets, rows),
            render(targets, rows, {}),
        ):
            self.assertEqual(restore(text), (targets, rows))
        with self.assertRaises(ValueError):
            restore(grouped(targets, rows[1:]))

    def test_disagreeing_tokenizers(self):
        t = ["long_function_name"]
        r = [[i, t[0], 1] for i in range(1, 20)]

        def conflict(s):
            return len(s), -len(s)

        with (
            patch("bench.vocabulary.codec.costs", side_effect=conflict),
            patch("bench.vocabulary.sweep.costs", side_effect=conflict),
        ):
            self.assertEqual(choose(t, r), {})
            self.assertEqual(select(t, r)[0], "plain")

    def test_sweep(self):
        s = json.loads((OUT / "sweep.json").read_text())
        self.assertEqual(sum(s["choices"].values()), s["batches"])
        for r in s["trials"]:
            for a, b in zip(r["plain"], r["selected"], strict=True):
                self.assertLessEqual(b, a)
