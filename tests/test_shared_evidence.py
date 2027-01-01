import unittest
from unittest.mock import patch

from bench.shared_evidence import study as s


class SharedEvidence(unittest.TestCase):
    def setUp(self):
        self.rows = [
            [str(i), "a.py" if i % 2 else "b.py", "f", [], ["left", "right"], i, 3, "False", None]
            for i in range(1, 13)
        ]

    def test_round_trip_and_order(self):
        for layout in s.HEADERS:
            encoded = s.load(s.dump(s.encode(self.rows, layout)))
            self.assertEqual(s.expand(encoded, layout), self.rows)
            self.assertIn(s.HEADERS[layout], s.render(self.rows, layout))
        with patch.object(s, "expand", return_value=self.rows[:-1]):
            with self.assertRaises(ValueError):
                s.render(self.rows, "values")

    def test_independent(self):
        sites = [self.rows[0], self.rows[2]]
        self.assertEqual(s.decode('{"3":"right","1":"left"}', sites), ["left", "right"])
        self.assertEqual(s.decode('{"1":null,"3":" right "}', sites), [None, "right"])
        for text in [
            '{"1":"left"}',
            '{"1":true,"3":"right"}',
            '{"1":null,"3":null,"4":null}',
            '{"1":"left","1":"right","3":null}',
            '{"1":"unknown","3":"left"}',
            "[]",
            "bad",
        ]:
            self.assertIsNone(s.decode(text, sites))

    def test_selector(self):
        with patch.object(s, "costs", side_effect=lambda t: (len(t), -len(t))):
            self.assertEqual(s.select(self.rows, "adaptive")[0], "flat")
        with patch.object(s, "costs", side_effect=lambda t: (len(t), len(t))):
            self.assertNotEqual(s.select(self.rows, "adaptive")[0], "flat")
            self.assertEqual(s.select(self.rows[:1], "adaptive")[0], "flat")

    def test_reference_is_hidden(self):
        record = dict(
            file="f.py", line=1, col=1, fn="f", known=[], choices=["x", "y"], value="z", truth="x"
        )
        self.assertEqual(s.evidence([("a", record)]), s.evidence([("a", record | dict(truth="y"))]))

    def test_order(self):
        with patch.object(s, "batches", return_value=[None] * 6):
            tasks = list(s.schedule())
        self.assertEqual(len(tasks), 24)
        for model in s.MODELS:
            first = [r["arm"] for r in tasks[::2] if r["model"] == model]
            self.assertEqual(first.count("flat"), 3)
            self.assertEqual(first.count("adaptive"), 3)


class Letters(unittest.TestCase):
    def test_bad_length_and_codes(self):
        from bench.shared_evidence.letters import parse, text_for

        rows = [
            ["1", "a.py", "f", [], ["x", "y"], 3, 8, "False", None],
            ["2", "a.py", "f", [], ["x", "y"], 4, 8, "False", None],
        ]
        self.assertEqual(parse("AB", rows), ["x", "y"])
        self.assertEqual(parse("B?", rows), ["y", None])
        self.assertEqual(parse("??", rows), [None, None])
        for bad in ["BAA", "A", "A B", "AC", "ab", "ΑB", None]:
            self.assertIsNone(parse(bad, rows))
        with self.assertRaises(ValueError):
            text_for(rows[::-1])
