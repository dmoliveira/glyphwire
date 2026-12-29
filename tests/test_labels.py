import random
import unittest

from glyphwire.compact import compact, expand_compact
from glyphwire.labels import labelled, restore_labels


class LabelTests(unittest.TestCase):
    def test_changing_labels_stay_local(self):
        raw = (
            "2026-09-08T09:03:10Z INFO worker=A event=retry host=east\n" * 7
            + "2026-09-08T09:03:11Z INFO worker=B event=done host=east\n" * 2
            + "2026-09-08T09:03:10Z INFO worker=A event=retry host=east\n"
        )
        expected = (
            "@10 repeat time=2026-09-08T09:03: 1:INFO 4:host=east\n"
            "7x 10Z worker=A event=retry\n2x 11Z worker=B event=done\n1x 10Z worker=A event=retry"
        )
        self.assertEqual(labelled(raw), expected)
        self.assertEqual(restore_labels(expected), raw)
        result = compact(raw, len, format="labels")
        self.assertEqual(result.kind, "labels")
        self.assertEqual(expand_compact(result.text, result.kind), raw)
        self.assertEqual(compact(raw, len, format="labels", minimum=1_000_000).text, raw)

    def test_edge_cases(self):
        for raw in ("a b\na  c\n", "a b\n", "a\tb\nc\n", "a\nb", "a\nb c\n", "a\r\nb\r\n"):
            with self.assertRaises(ValueError):
                labelled(raw)
        for bad in (
            "@2 once\na\na",
            "@3 once\na\nb",
            "@2 once 0:a 0:a\na\nb",
            "@2 once 2:a\na\nb",
            "@02 once\na\nb",
            "@2 repeat\n1x a\n1x b",
            "@2 repeat\n0x a\n2x b",
            "@2 once time=bogus\na\nb",
            "@4096 repeat 0:" + "é" * 150 + "\n4095x a\n1x b",
        ):
            with self.assertRaises(ValueError):
                expand_compact(bad, "labels")

    def test_distinct_lines_and_runs(self):
        rng = random.Random(129)
        for _ in range(100):
            terms = ["03", "ü", "null", "*", "a=b", "🎈", "xxx:", "0042", "@", "time=17:04"]
            raw = "".join(
                f"INFO key={i} name={rng.choice(terms)} :proof\n" * rng.randint(1, 7)
                for i in range(rng.randint(2, 38))
            )
            self.assertEqual(restore_labels(labelled(raw)), raw)
            result = compact(raw, len, format="labels")
            self.assertLessEqual(result.after, result.before)
            self.assertEqual(expand_compact(result.text, result.kind), raw)
