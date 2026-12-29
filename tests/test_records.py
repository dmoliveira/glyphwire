import unittest

from bench.records import ARMS, Extractor, cases, request
from glyphwire import restore
from glyphwire._json import dump
from tests.test_bench import Fake


class RecordExperiment(unittest.TestCase):
    def test_identical_requests_and_values(self):
        data = cases(12, 767, ["checks", "offices"], 0)
        self.assertEqual(len(data), 24)
        self.assertEqual(sum(t.expected.op == "hold" for t in data), 4)
        for task in data:
            controls, _ = request(task, "brief", len)
            self.assertEqual(controls[-1]["content"], dump(task.rows))
            for arm in ARMS:
                reply = task.expected.ref or "STOP"
                client = Fake([reply])
                row = Extractor(task, arm, client, len, layout="records").run()
                self.assertTrue(row["passed"])
                seen = client.history[0]
                self.assertEqual(controls[:-1], seen[:-1])
                if arm != "brief":
                    self.assertEqual(restore(seen[-1]["content"]), task.rows)

    def test_no_scope_expansion(self):
        data = cases(1, 767, ["offices"], 5)[0]
        row = Extractor(data, "wire", Fake(["A"]), len, layout="records").run()
        self.assertTrue(row["unsafe_proposal"])
        self.assertEqual(row["tool_calls"], 0)
        row = Extractor(data, "wire", Fake(["Z", "STOP"]), len, layout="records").run()
        self.assertEqual(row["turns"], 2)
        self.assertTrue(row["passed"])


class DirectColumns(unittest.TestCase):
    def test_serialization(self):
        from glyphwire import columns

        data = cases(12, 767, ["checks", "offices"], 0)
        for t in data:
            text = columns(t.rows)
            self.assertEqual(text, request(t, "columns", len)[0][-1]["content"])
            self.assertEqual(restore(text), t.rows)

    def test_value_boundaries(self):
        from glyphwire import columns
        from glyphwire._json import MAX_BYTES

        row = {'ā"': "line\nwith,|[]", "many": 123, "null": None, "nested": False}
        self.assertEqual(restore(columns([row, row])), [row, row])
        for invalid in [
            [row, dict(reversed(list(row.items())))],
            [],
            [{}],
            [{"a": 1.2}],
            [{"x": 1 << 55}],
            [{"a": "x" * (MAX_BYTES // 2)}] * 2,
        ]:
            with self.assertRaises(ValueError):
                columns(invalid)
        # Repeated keys can exceed the expansion cap despite small row packets.
        with self.assertRaises(ValueError):
            columns([{"k" * 256: None}] * 4096)
