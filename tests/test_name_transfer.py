import unittest

from bench.transfer_names.codec import decode, encode
from bench.transfer_names.report import analyze, challenge, restore
from bench.transfer_names.study import MODELS, plans, route, stress
from bench.verification.study import digest, render
from glyphwire._json import dump


class Transfer(unittest.TestCase):
    def test_all_synthetic_vectors(self):
        rows = stress()
        for i in range(256):
            self.assertEqual(encode(rows, decode(rows, str(i))), str(i))

    def test_mixed_radix(self):
        rows = stress()[:2]
        rows[0][4] = ["a", "b", "c"]
        for i, a in enumerate(rows[0][4]):
            for j, b in enumerate(rows[1][4]):
                self.assertEqual(decode(rows, str(i * 2 + j)), [a, b])
                self.assertEqual(encode(rows, [a, b]), str(i * 2 + j))

    def test_invalid_codes(self):
        rows = stress()
        for text in ("", "-1", "00", "256", "٠", "1.0"):
            with self.assertRaises(ValueError):
                decode(rows, text)
        with self.assertRaises(ValueError):
            encode(rows, ["missing"])
        rows[0][4] = ["x", "x"]
        with self.assertRaises(ValueError):
            decode(rows, "0")

    def test_stress_has_no_injective_decode(self):
        labels, rest = route(stress())
        self.assertEqual(rest, [])
        result = challenge(dict.fromkeys(MODELS, labels))
        for group in result.values():
            self.assertEqual((group["correct"], group["wrong"]), (8, 8))

    def test_abstentions_stay_unresolved(self):
        labels, _ = route(stress())
        result = challenge(dict(zip(MODELS, [labels, [None] * 8], strict=True)))
        self.assertEqual(result["agreement"]["review"], 16)
        self.assertEqual(result["local"]["wrong"], 8)

    def test_restore(self):
        self.assertEqual(restore([None, "x", None], ["y", None]), ["y", "x", None])
        with self.assertRaises(ValueError):
            restore(["x"], ["x"])

    def setUp(self):
        a = stress()[0]
        b = stress()[1]
        b[7] = "1"
        self.tasks = {
            "a": dict(rows=[a], truth=["source"]),
            "b": dict(rows=[b], truth=["left"]),
            "c": dict(rows=[a, b], truth=["source", "left"]),
        }
        self.raw = []
        for _, _, _, _, schedule in plans(self.tasks):
            for p, rows in schedule:
                call = dict(
                    hash=digest(render(rows, "flat")),
                    seconds=1,
                    elapsed=1.1,
                    steps=[[20, 0]],
                    output=5,
                    calls=0,
                    reply=dump({r[0]: None for r in rows}),
                )
                self.raw.append(dump(dict(**p, call=call, routing=0.001)))

    def replay(self):
        return analyze(dict(tasks=self.tasks, counts={}), "\n".join(self.raw))

    def test_cost_reuse_and_empty(self):
        d = self.replay()
        self.assertEqual(d["physical"]["requests"], 10)
        b = d["groups"]["agreement"]["batches"]
        self.assertEqual(b["a"]["local"]["turns"], 0)
        self.assertEqual(b["b"]["local"]["tokens"], b["b"]["full"]["tokens"])
        self.assertEqual(b["c"]["local"]["correct"], 1)

    def test_missing_observation(self):
        self.raw.pop()
        with self.assertRaises(ValueError):
            self.replay()

    def test_changed_packet(self):
        self.tasks["a"]["rows"][0][1] = "changed.py"
        with self.assertRaises(ValueError):
            self.replay()
