"""Differentially test the example search against all 9,000 allowed expressions."""

import random
import unittest

from bench.edits import REF
from glyphwire import EditSlot
from glyphwire._json import MAX_INT
from glyphwire.distinguish import _arithmetic, _boolean, distinguishing_input


class Counterexamples(unittest.TestCase):
    def test_menu_omission(self):
        src = "return age > 18"
        slot = EditSlot(src, "A", 1)
        menu = ["age>18", "age<=18"]
        self.assertEqual(
            slot.select_preview(src, menu, [[18, True]]), {"status": "needs-check", "input": 19}
        )
        self.assertEqual(
            slot.select_preview(src, menu, [[18, True], [19, True]]), {"status": "no-match"}
        )
        # A single false observation at 17 cannot exclude age != 17.
        examples = [[17, False], [18, True], [19, True]]
        answer = slot.select_preview(src, ["age>=18"], examples)
        self.assertEqual(answer["status"], "needs-check")
        self.assertNotIn(answer["input"], (17, 18, 19))
        self.assertNotIn("source", answer)
        self.assertEqual(
            slot.select_preview(src, ["age>=18"], examples + [[16, False]])["status"], "preview"
        )

    def test_equivalent_expressions_and_zero(self):
        src = "return x == 3"
        slot = EditSlot(src, "A", 1)
        for rule in ("x+0", "x-0", "x*1"):
            self.assertEqual(slot.select_preview(src, [rule], [[0, 0], [1, 1]])["reply"], rule)
        self.assertEqual(slot.select_preview(src, ["x*0"], [[0, 0]])["status"], "needs-check")
        self.assertEqual(
            slot.select_preview(src, ["x>8"], [[7, False], [8, False], [9, True], [10, True]])[
                "status"
            ],
            "preview",
        )

    def test_all_fitting_expressions_and_witnesses(self):
        rng = random.Random(37738)
        # 9 operators × 5 literals × 5 evidence sets. Independently check
        # every alternative, then verify the actual disagreement on a witness.
        for op, fn in REF.items():
            for n in (0, 1, 18, 998, 999):
                bags = [
                    [0],
                    [n, n],
                    [-MAX_INT, MAX_INT] if n == 0 or type(fn(n, n)) is bool else [-5, -1, 1],
                    [n - 1, n, n + 1],
                    [rng.randrange(-10, 1010) for _ in range(17)] + [n - 1, n, n + 1],
                ]
                for inputs in bags:
                    checks = [(x, fn(x, n)) for x in inputs]
                    # For x+0 and x-0 the extreme cases also check float-free arithmetic.
                    with self.subTest(op=op, n=n, inputs=inputs):
                        expected = set()
                        for other, f in REF.items():
                            if type(f(0, 0)) is not type(checks[0][1]):
                                continue
                            for k in range(1000):
                                if all(f(x, k) == y for x, y in checks):
                                    expected.add((other, k))
                        got = _boolean if type(checks[0][1]) is bool else _arithmetic
                        self.assertEqual(set(got(checks)), expected)
                        witness = distinguishing_input(op, n, checks, REF)
                        if witness is not None:
                            self.assertNotIn(witness, inputs)
                            self.assertTrue(
                                any(REF[o](witness, k) != fn(witness, n) for o, k in expected)
                            )
                        else:
                            # All comparison cut points plus two distinct arithmetic inputs.
                            for other, k in expected:
                                self.assertTrue(
                                    all(REF[other](x, k) == fn(x, n) for x in range(-1, 1001))
                                )
