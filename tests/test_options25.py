import unittest
from collections import Counter
from itertools import groupby

from bench.options25.cases import TASKS, details, rule, tests
from bench.options25.study import jobs, proposal, short_jobs


class Options(unittest.TestCase):
    def test_combinations(self):
        for k in TASKS:
            cases = tests(k)
            self.assertEqual(len({t["call"] for t in cases}), 32)
            self.assertEqual(
                Counter(t["group"] for t in cases), dict(control=16, single=4, interaction=12)
            )
            for t in cases:
                if t["group"] == "control":
                    self.assertEqual(t["want"], t["before"])
            self.assertTrue(any(t["before"] != t["want"] for t in cases))

    def test_order(self):
        for k in TASKS:
            kind, order, new, _, args = details(k)
            self.assertEqual(set(order), set(args))
            self.assertIn(new, order)
            self.assertEqual(rule(k, "compact").split(": ")[1].split(">"), order)
            self.assertEqual(rule(k, "brief"), "")
        self.assertEqual(
            Counter((details(k)[0], details(k)[1].index(details(k)[2])) for k in TASKS),
            {(kind, i): 2 for kind in ("pick", "chain") for i in range(3)},
        )

    def test_schedule(self):
        for m in range(2):
            plan = list(jobs(m))
            original = {(r["task"], r["arm"]): p for r, p in plan}
            self.assertEqual(len(original), 36)
            for start in (0, 18):
                orders = [
                    tuple(r["arm"] for r, p in g)
                    for k, g in groupby(plan[start : start + 18], key=lambda v: v[0]["task"])
                ]
                self.assertEqual(len(set(orders)), 6)
            extra = list(short_jobs(m))
            self.assertEqual(len(extra), 24)
            for r, p in extra:
                self.assertEqual(p, original[r["task"], r["arm"].removeprefix("short-")])

    def test_guard(self):
        for bad in (
            "[]",
            '[[1,""]]',
            '[[2,""],[2,""]]',
            '[[2,"    pass"]]x',
            '[[2,"    pass"],[3,"def other():"]]',
        ):
            self.assertIsNone(proposal(dict(task="invoice", reply=bad))[1])

    def test_explicit_policy(self):
        from itertools import permutations

        from bench.options25.cases import render

        for flags in permutations(["x", "xy", "z_3"]):
            self.assertEqual(
                render("pick", flags, "compact").split(": ")[1].split(">"), list(flags)
            )
        for flags in [[], ["a", "b", "a"], ["a", "b", "x\ny"], ["a", "b", "if"], ["a", "b", "x>y"]]:
            with self.assertRaises(ValueError):
                render("chain", flags, "compact")

    def test_alternative_orders(self):
        from bench.options25.ambiguity import alternatives

        for key in TASKS:
            report = alternatives(key)
            self.assertGreaterEqual(report["distinct"], 2)
            for failed in report["mismatches"].values():
                self.assertTrue(all(tests(key)[i]["group"] == "interaction" for i in failed))

    def test_transfer_order(self):
        from bench.options25.study import DEV, LEAN
        from bench.options25.transfer import history, keys, schedule

        repos = [history.CASES[k][0] for k in keys()]
        self.assertEqual(len(repos), len(set(repos)))
        self.assertEqual(len(repos), 14)
        for m in range(2):
            plan = list(schedule(m))
            self.assertEqual(len(plan), 28)
            self.assertEqual(
                Counter(r["arm"] for r, _, _, _ in plan[::2]), dict(short=7, standard=7)
            )
            for i in range(0, len(plan), 2):
                (_, s, d, p), (_, s2, d2, p2) = plan[i : i + 2]
                self.assertEqual((s, p), (s2, p2))
                self.assertEqual({d, d2}, {LEAN, DEV})

    def test_archived_reports(self):
        import json

        from bench.options25 import report, transfer
        from bench.options25.cases import OUT

        self.assertEqual(report.analyze(), json.loads((OUT / "summary.json").read_text()))
        self.assertEqual(
            transfer.report(OUT / "transfer"),
            json.loads((OUT / "transfer/summary.json").read_text()),
        )
