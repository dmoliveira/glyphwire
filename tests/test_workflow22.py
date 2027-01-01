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


class PairedTests(unittest.TestCase):
    def test_matched_sample_and_extra_turn(self):
        from bench.workflow22.prefetch import item
        from bench.workflow22.report import compare

        rows = []
        for j, job in enumerate(schedule(), 1):
            if job["arm"] == "combined":
                continue
            short = job["arm"] == "trim"
            raw = job | dict(
                job=j, steps=[[50 if short else 100, 0]], output=10, seconds=1.0, calls=0
            )
            rows.append(item(raw, job["arm"], True, True))
        result = compare(rows, "full", "trim")
        self.assertAlmostEqual(result["saved"]["tokens"], 100 * 50 / 110)
        self.assertEqual(result["ci"]["tokens"], [result["saved"]["tokens"]] * 2)
        candidate = next(r for r in rows if r["arm"] == "trim")
        candidate["turns"] = 2
        candidate["session_prompts"] = [[[25, 0], [25, 0]]]
        result = compare(rows, "full", "trim")
        self.assertEqual(result["extra"], [candidate["job"]])
        self.assertFalse(result["expand"])

    def test_retry_scope_and_inline_match(self):
        from bench.workflow22.prefetch import plan

        for meta, prompt in plan():
            job = meta | dict(arm="combined")
            self.assertEqual(prompt, "\n".join(request(job, None)))
            retry, _ = request(job, dict(reply="[]", error="address"))
            self.assertIn("editable=", retry)
            self.assertIn("fixed=signature,docstring", retry)


class ViewTest(unittest.TestCase):
    def test_no_execution_and_preserved_positions(self):
        from bench.workflow22.view import render

        s = '"""About"""\nraise ValueError("never executed")\n\n# standalone\ndef f(v):\n    "Example"\n    return v # keep\n'
        self.assertEqual(
            render(s), '2|raise ValueError("never executed")\n5|def f(v):\n7|    return v # keep'
        )
        self.assertEqual(len(render(s, True).splitlines()), 7)
        with self.assertRaises(ValueError):
            render(s.replace("\n", "\r\n"))

    def test_request_matches_cli(self):
        from bench.workflow22.view import render

        for k in CASES:
            text = fixture(k)[1]
            for arm in ARMS:
                self.assertEqual(
                    render(text, arm == "full"), request(dict(arm=arm, key=k), None)[1]
                )
