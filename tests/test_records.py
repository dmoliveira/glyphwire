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
