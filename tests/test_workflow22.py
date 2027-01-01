import unittest
from collections import Counter

from bench.workflow22.cases import CASES, fixture, read
from bench.workflow22.study import ARMS, MODELS, patch, request, schedule, score, visible
from glyphwire._json import dump


class Workflow(unittest.TestCase):
    def test_schedule(self):
        self.assertEqual(
            Counter((j["key"], j["model"], j["arm"]) for j in schedule()),
            {(k, m, a): 1 for k in CASES for m in MODELS for a in ARMS},
        )

    def test_restorations(self):
        for k in CASES:
            a, b, _ = fixture(k)
            self.assertEqual(len(a.splitlines()), len(b.splitlines()))
            edits = [
                [i, x]
                for i, (x, y) in enumerate(zip(a.splitlines(), b.splitlines(), strict=True), 1)
                if x != y
            ]
            self.assertEqual(len(edits), 1)
            self.assertIn(edits[0][0], visible(b, "trim"))
            self.assertEqual(patch(dict(key=k), dump(edits)), a)
            r = read("reference")[k]
            self.assertIsNone(
                score(dict(key=k), dump(edits), 1, True, recorded=r["good"][4:])["error"]
            )
            self.assertIsNotNone(
                score(dict(key=k), dump(edits), 1, True, recorded=r["broken"][4:])["error"]
            )

    def test_rejected(self):
        k = "offset"
        _, _, n = fixture(k)
        for i in (n.lineno, n.lineno + 1, n.end_lineno + 1, False, 0, "03"):
            with self.assertRaises(ValueError):
                patch(dict(key=k), dump([[i, "    pass"]]))
        self.assertEqual(score(dict(key=k), "[]", 0, False)["error"], "missing read")
        with self.assertRaises(ValueError):
            patch(dict(key=k), dump([[n.end_lineno, "    pass\nx=1"]]))

    def test_examples(self):
        for k in CASES:
            p, t, c = [request(dict(key=k, arm=a), None) for a in ARMS]
            self.assertEqual(p[0], t[0])
            self.assertEqual(t[1], c[1])
            self.assertLess(len(t[1]), len(p[1]))
            self.assertTrue(c[0].startswith(t[0] + "\n"))
            self.assertIn(CASES[k][-1][1], c[0])
            self.assertNotIn(CASES[k][-1][1], t[0])

    def test_no_silent_string_change(self):
        with self.assertRaises(ValueError):
            visible('x="""first\n# literal\nlast"""', "trim")
