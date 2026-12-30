import unittest

from bench.timing_split import split


class TimingOrder(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(
                task_id=i // 2,
                rep=i % 2,
                pos=(i + j) % 2,
                arm=arm,
                elapsed_ns=length * 1000000,
                ok=True,
                trace=[dict(input=4, output=2)],
            )
            for i, block in enumerate(((120, 20), (30, 31), (33, 34), (32, 33)))
            for j, (arm, length) in enumerate(zip(("baseline", "candidate"), block, strict=True))
        ]

    def test_mean_hides_slowdowns(self):
        results = split(self.rows, "baseline", "candidate")
        self.assertGreater(results["all"]["time_saved_pct"], 0)
        self.assertEqual(results["all"]["slower"], 3)
        self.assertEqual(results["all"]["median_ms_saved"], -1.0)
        self.assertEqual(results["all"]["candidate_tokens"], 24)
        for first, second in (("baseline_first", "candidate_first"), ("sweep_1", "sweep_2")):
            for key in (
                "pairs",
                "baseline_ns",
                "candidate_ns",
                "slower",
                "faster",
                "baseline_tokens",
            ):
                self.assertEqual(results[first][key] + results[second][key], results["all"][key])

    def test_no_missing_or_repeated_pairs(self):
        for bad in [
            self.rows[:-1],
            self.rows[:-2],
            self.rows + self.rows[:1],
            [self.rows[0] | dict(pos=1), *self.rows[1:]],
            [self.rows[0] | dict(pos=1), self.rows[1] | dict(pos=0), *self.rows[2:]],
        ]:
            with self.assertRaises(ValueError):
                split(bad, "baseline", "candidate")

    def test_turns_and_coverage(self):
        self.rows[1]["ok"] = False
        self.rows[3]["trace"].append(dict(input=1, output=1))
        self.rows[6]["ok"] = False
        total = split(self.rows, "baseline", "candidate")["all"]
        self.assertEqual([total[k] for k in ("lost", "gained", "extra_turns")], [1, 1, 1])
