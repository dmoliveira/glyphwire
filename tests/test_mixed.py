import json
import unittest

from bench.mixed.report import OUT, analyze, replay
from bench.mixed.study import CALLER, CASES, DEP, EXPECTED, Job


class Mixed(unittest.TestCase):
    def test_stale_snapshot(self):
        for task in CASES:
            for path in (CALLER, DEP):
                for i in range(2):
                    job = Job(task, "hybrid")
                    job.sites[i][0][path] += "\n# changed\n"
                    before = job.misses
                    job.failures()
                    self.assertEqual(job.misses, before + 1)
                    self.assertEqual(
                        job.apply(" ".join("AB"[EXPECTED[task][j]] for j in job.pending)),
                        "Stale. Stop.",
                    )

    def test_rollback_then_recover(self):
        for task in CASES:
            job = Job(task, "hybrid")
            for bad in (
                "",
                "A B C",
                "unknown",
                " ".join("BA"[EXPECTED[task][i]] for i in job.pending),
            ):
                self.assertIn("Rejected", job.apply(bad))
                self.assertEqual(job.versions_now(), job.versions)
            self.assertEqual(
                job.apply(" ".join("AB"[EXPECTED[task][i]] for i in job.pending)), "Passed."
            )
            self.assertTrue(job.finish()["passed"])

    def test_all_combinations(self):
        for task in CASES:
            for a in range(2):
                for b in range(2):
                    job = Job(task, "agent")
                    job.apply(" ".join(job.sites[i][1][x] for i, x in enumerate((a, b))))
                    self.assertEqual(job.finish()["passed"], (a, b) == EXPECTED[task])

    def test_replay(self):
        self.assertEqual(analyze(OUT), json.loads((OUT / "summary.json").read_text()))
        r = json.loads((OUT / "trials.jsonl").read_text().splitlines()[0])
        r["actions"][0]["result"] = "invalid"
        with self.assertRaises(ValueError):
            replay(r)
