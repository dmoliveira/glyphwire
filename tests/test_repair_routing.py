import ast
import unittest
from itertools import permutations
from unittest.mock import patch

from bench.routing import source, study
from bench.routing.report import fixture, replay
from glyphwire._json import dump


class RoutingTest(unittest.TestCase):
    def setUp(self):
        files = {"demo.py": "é = 1; foo(x=é); bar(width=w, height=h); baz(p=1, q=2)\n"}
        sites = [
            ("demo.py", n.lineno, n.col_offset, n.func.id)
            for n in ast.walk(ast.parse(files["demo.py"]))
            if isinstance(n, ast.Call)
        ]
        for module in (source, study):
            mock = patch.object(module, "sample", return_value=(sites, files))
            mock.start()
            self.addCleanup(mock.stop)
        self.addCleanup(fixture.cache_clear)

    def test_same_line_unicode_and_reversed(self):
        job = study.Job("demo", "local")
        self.assertEqual(job.fixed, {1: ["x"]})
        self.assertTrue(job.finish('[["width","height"],["p","q"]]')["passed"])
        result = job.finish('[["height","width"],["p","q"]]')
        self.assertTrue(result["valid"])
        self.assertFalse(result["passed"])
        self.assertEqual(result["wrong"], [2])

    def test_reject(self):
        job = study.Job("demo", "plain")
        for text in [
            "null",
            "[]",
            "NaN",
            dump([["x"], ["width", "width"], ["p", "q"]]),
            dump([["x"], ["width", False], ["p", "q"]]),
        ]:
            self.assertFalse(job.finish(text)["valid"])
        job.broken["demo.py"] += "\n"
        with self.assertRaises(ValueError):
            job.finish("[]")

    def test_retry_replay(self):
        class Fake:
            replies = iter(["bad", '[["width","height"],["p","q"]]'])

            def session(self, *args, **kwargs):
                return dict(
                    reply=next(self.replies), calls=0, steps=[[15, 0]], output=4, seconds=0.000001
                )

        row = study.run(Fake(), dict(task="demo", arm="local", model="fake"))
        checked = replay(row)
        self.assertFalse(checked["first_correct"])
        self.assertTrue(checked["passed"])
        self.assertEqual(checked["tokens"], 38)
        self.assertEqual(checked["retries"], 1)
        with self.assertRaises(ValueError):
            replay(row | dict(hash="bad"))

    def test_orders(self):
        for m in study.MODELS:
            arms = [p["arm"] for p in study.schedule() if p["model"] == m]
            self.assertCountEqual(
                [tuple(arms[i : i + 3]) for i in range(0, len(arms), 3)], permutations(study.ARMS)
            )

    def test_routing(self):
        with patch.object(study, "costs", side_effect=lambda s: (len(s), len(s))):
            job = study.Job("demo", "routed")
            self.assertIn(job.layout, dict(study.options(job.pending)))
            self.assertEqual(len(job.text), min(len(v) for _, v in study.options(job.pending)))
        with patch.object(study, "costs", side_effect=lambda s: (len(s), -len(s))):
            self.assertEqual(study.Job("demo", "routed").layout, "plain")


class SpellingControl(unittest.TestCase):
    def test_intentional_swap(self):
        from bench.routing.alignment import hint, paired

        call = ast.parse("flip(left=right, right=left)").body[0].value
        expected = [k.arg for k in call.keywords]
        guess = paired([hint(k.value) for k in call.keywords], sorted(expected))
        self.assertEqual(guess, ["right", "left"])
        self.assertNotEqual(guess, expected)
        self.assertIsNone(paired(["left", "left"], sorted(expected)))
        self.assertIsNone(paired([None, None], sorted(expected)))


class FramingTest(unittest.TestCase):
    def test_trim_only(self):
        from bench.routing.recovery import normalize

        rows = [[1, ["_async_wrapper", "exception"]]]
        values = [["_async_wrapper", "exception"]]
        self.assertEqual(normalize(dump([[" _async_wrapper", "exception\t"]]), rows), dump(values))
        for bad in (
            "_async wrapper",
            "_async_wrapper\n",
            "exception",
            "Exception",
            "\u200b_async_wrapper",
            7,
        ):
            self.assertIsNone(normalize(dump([[bad, "exception"]]), rows))
