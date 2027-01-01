import unittest

from bench.verification.agreement import agree
from bench.verification.control import predict
from bench.verification.followup import restore
from bench.verification.report import policies, score, table
from bench.verification.study import digest, render, supported
from glyphwire._json import dump


def site(i, value):
    return [str(i), "a.py", "f", [], ["x", "y"], 1, 0, value, None]


def call(rows, answers):
    return dict(
        hash=digest(render(rows, "flat")),
        reply=dump({s[0]: a for s, a in zip(rows, answers, strict=True)}),
        steps=[[25, 2]],
        output=4,
        calls=0,
        seconds=1,
        elapsed=1.5,
    )


class Verification(unittest.TestCase):
    def test_direct_control_does_not_use_truth(self):
        r = dict(choices=["source", "destination"], value="source", truth="destination")
        self.assertEqual(predict(r), "source")
        self.assertIsNone(predict(dict(r, choices=["target", "destination"])))

    def test_agreement(self):
        self.assertEqual(
            agree(["x", "y", None, "x"], ["x", "x", "y", None]), ["x", None, None, None]
        )
        with self.assertRaises(ValueError):
            agree(["x"], [])

    def test_syntax(self):
        for value in ["x", "(x)", "obj.x"]:
            self.assertTrue(supported(site(1, value), "x"))
        for value in ["'x'", "obj.x()", "x+y", "xx", "x.y", "x[0]", "("]:
            self.assertFalse(supported(site(1, value), "x"))

    def setUp(self):
        self.rows = [site(1, "x"), site(2, "1"), site(3, "2")]
        self.r = dict(
            first=call(self.rows, ["x", "y", None]),
            check=call(self.rows[1:2], ["y"]),
            ids=["2"],
            routing=0.01,
            task="a",
            model="m",
        )
        self.other = call(self.rows, ["y", "x", "y"])

    def test_blind_subset_can_disagree_with_full(self):
        variants = policies(self.r, self.other, self.rows)
        self.assertEqual(variants["selective"][0], ["x", "y", None])
        self.assertEqual(variants["defer"][0], ["x", None, None])
        self.assertEqual(variants["full"][0], [None] * 3)
        stats = table([score(self.r, a, *v, ["y", "x", "y"]) for a, v in variants.items()])
        self.assertEqual(stats["selective"]["wrong"], 2)
        self.assertEqual(stats["selective"]["tokens"], 58)
        self.assertEqual(stats["full"]["caught"], 2)
        self.assertEqual(stats["defer"]["turns"], 1)

    def test_invalid_check(self):
        self.r["check"]["reply"] = '{"1":"y"}'
        self.assertEqual(policies(self.r, self.other, self.rows)["selective"][0], ["x", None, None])

    def test_full_and_empty_routes(self):
        for answers, ids, turns in [
            (["y", "x", "y"], ["1", "2", "3"], 2),
            (["x", None, None], [], 1),
        ]:
            r = dict(self.r, first=call(self.rows, answers), check=None, ids=ids)
            self.assertEqual(len(policies(r, self.other, self.rows)["selective"][1]), turns)

    def test_residual_ids_and_invalid(self):
        rows = [site(1, "1"), site(2, "obj.x"), site(3, "3")]
        req = call(rows[::2], ["x", "y"])
        self.assertEqual(restore(rows, req), ["x", "x", "y"])
        self.assertEqual(restore(rows, dict(req, reply="{}")), [None, "x", None])

    def test_audit(self):
        for change in (dict(ids=["1"]), dict(check=None), dict(routing=-1), dict(check=self.other)):
            with self.assertRaises(ValueError):
                policies(self.r | change, self.other, self.rows)
