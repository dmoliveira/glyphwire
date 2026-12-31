"""History packets are self-contained and never trust a previous response."""

import unittest
from random import Random

from bench.windows.codec import WIDTH, candidates, choose, decode
from bench.windows.server import TOOL, call
from bench.windows.study import ARMS, KINDS, WINDOWS, measure, schedule
from glyphwire._json import dump


class Windows(unittest.TestCase):
    def test_all_path_lifetimes(self):
        names = [f"src/{i:03}/file λ\t\n" for i in range(256)]
        rows = [[path for mask, path in enumerate(names) if mask & (1 << i)] for i in range(WIDTH)]
        for text in candidates(5, rows).values():
            self.assertEqual(decode(text, 5), rows)

    def test_random_histories(self):
        rng = Random(89211)
        for _ in range(300):
            rows = [
                sorted(rng.sample(["a", "b", "\\", '"', "🙂", "<|endoftext|>"], rng.randrange(7)))
                for _ in range(WIDTH)
            ]
            options = candidates(0, rows)
            for text in options.values():
                self.assertEqual(decode(text, 0), rows)
            best = choose(0, rows, "bytes")
            self.assertEqual(len(best.encode()), min(len(s.encode()) for s in options.values()))

    def test_repeated_empty_is_a_result(self):
        rows = [[]] * WIDTH
        for text in candidates(0, rows).values():
            result = decode(text, 0)
            self.assertEqual(rows, result)
            result[0].append("a")
            self.assertEqual(result[1], [])

    def test_bad_scope_reference_or_path(self):
        for packet in (
            [1, []],
            [False, []],
            [1, "b", []],
            [0, "bad", []],
            [0, "r", [None] * 8],
            [0, "r", [[]] * 7],
            [0, [None] * 8],
            [0, [["z", "a"]] * 8],
            [0, [["a", "a"]] * 8],
            [0, [[1]] * 8],
            [0, [[""]] * 8],
            [0, [["a\0b"]] * 8],
            [0, "b", [[0, ["a"]]]],
            [0, "b", [[256, ["a"]]]],
            [0, "b", [[True, ["a"]]]],
            [0, "b", [[1, ["a"]], [2, ["a"]]]],
            [0, "b", [[1, []]]],
        ):
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                decode(dump(packet), 0)
        for step in (False, 1, None):
            with self.assertRaises(ValueError):
                decode(dump([0, step, []]), 0, 0)

    def test_server_rejects_bad_keys(self):
        for args in (
            dict(key=0, read=True),
            dict(key=False, read=0),
            dict(key=-1, read=0),
            dict(key=0, read=8),
            dict(key=0, read="foo"),
            dict(key=0, read=1, extra=3),
        ):
            with self.assertRaises(ValueError):
                call(([[[]] * WIDTH], None), "tools/call", dict(name=TOOL, arguments=args))

    def test_well_formed_but_stale(self):
        with self.assertRaisesRegex(ValueError, "differs"):
            measure(lambda *args, **kw: dump([0, "b", []]), 0, "bytes", [["a"]] * 8)

    def test_reversal(self):
        trials = list(schedule())
        self.assertEqual(len(trials), 2 * WINDOWS * len(KINDS) * len(ARMS))
        self.assertEqual(len({(r["rep"], r["arm"], r["key"]) for r in trials}), len(trials))
        for a, b in zip(trials, reversed(trials), strict=True):
            self.assertEqual(a | dict(rep=1 - a["rep"], pos=len(ARMS) - 1 - a["pos"]), b)

    def test_transfer_balanced(self):
        from collections import Counter

        from bench.windows import transfer
        from bench.windows.study import reads

        counts = Counter((r["key"], r["arm"], r["pos"]) for r in transfer.schedule())
        self.assertEqual(set(counts.values()), {4})
        self.assertEqual(len(counts), (WINDOWS + transfer.EXTRA) * len(KINDS) * 9)
        self.assertEqual([reads("fixed", k)[0] for k in range(3)], ["bitmap", "bitmap", "plain"])
        rows = [["a"]] * 8
        reply = call(
            ([rows], None), "tools/call", dict(name=TOOL, arguments=dict(key=0, read="bitmap"))
        )
        self.assertEqual(decode(reply["content"][0]["text"], 0), rows)
