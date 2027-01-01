import unittest
from collections import Counter
from itertools import groupby

from bench.shape24.grade import verify
from bench.shape24.study import ARMS, PAIRS, compact_jobs, edits, jobs, old, parse


class Shape(unittest.TestCase):
    def test_schedule(self):
        self.assertEqual(len(PAIRS), 12)
        for a, b in PAIRS:
            self.assertNotEqual(old.CASES[a][0], old.CASES[b][0])
        for m in range(2):
            plan = list(jobs(m))
            self.assertEqual(len(plan), 45)
            orders = Counter()
            groups = {}
            for k, g in groupby(plan, key=lambda j: j[0]["task"]):
                d = {j[0]["arm"]: j for j in g}
                self.assertEqual(set(d), set(ARMS))
                self.assertEqual(d["object"][1:4], d["schema"][1:4])
                self.assertIsNone(d["object"][4])
                self.assertTrue(d["schema"][4])
                groups[k] = d["array"][1:3]
                if len(groups) <= 12:
                    orders[tuple(d)] += 1
            self.assertEqual(len(orders), 6)
            self.assertEqual(set(orders.values()), {2})
            self.assertEqual({r["task"]: (p, s) for r, p, s, _, _ in compact_jobs(m)}, groups)

    def test_same_edits(self):
        goal = {"A": [[12, "  a|b\n  c"]], "B": [[57, ""]]}
        for name, raw in [
            ("compact", r'{"e":["A12|  a|b\n  c","B57|"]}'),
            ("array", r'[["A",[[12,"  a|b\n  c"]]],["B",[[57,""]]]]'),
            ("object", r'{"edits":[{"f":"A","n":12,"s":"  a|b\n  c"},{"f":"B","n":57,"s":""}]}'),
        ]:
            self.assertEqual(edits(raw, name, "AB"), goal)
            for tail in ("]", "\\", "{}", " junk"):
                with self.assertRaises(ValueError):
                    edits(raw + tail, name, "AB")

    def test_bad_shape(self):
        for raw in (
            '{"e":["A001|"]}',
            '{"e":["C12|"]}',
            '{"e":["A1"]}',
            '{"e":[1]}',
            '{"e":["A١|"]}',
            '{"e":[],"e":[]}',
        ):
            with self.assertRaises(ValueError):
                edits(raw, "compact", "AB")
        for n in ('"1"', "true", "1.5"):
            with self.assertRaises(ValueError):
                edits('{"edits":[{"f":"A","n":' + n + ',"s":""}]}', "schema", "AB")

    def test_rejections(self):
        m = next(jobs(0))[0]
        self.assertEqual(parse(m | dict(arm="compact", reply='{"e":["A12|"]}'))[0], "targets")
        with self.assertRaises(ValueError):
            verify(m | dict(calls=1), m)

    def test_counterfactual_representations(self):
        from bench.shape24.wire import encode

        goal = {"A": [[12, "  x|y\n  z"]], "B": [[3, ""]]}
        for arm, text in encode(goal).items():
            self.assertEqual(edits(text, arm, "AB"), goal)

    def test_archived_comparisons(self):
        import json

        from bench.shape24 import cue, report
        from bench.shape24.study import OUT

        self.assertEqual(report.analyze(), json.loads((OUT / "summary.json").read_text()))
        self.assertEqual(
            cue.summary(OUT / "cue"), json.loads((OUT / "cue/summary.json").read_text())
        )
