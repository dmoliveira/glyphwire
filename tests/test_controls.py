import csv
import io
import unittest

from bench.agent import HOLD
from bench.controls import ARMS, FAMILIES, SEEDS, SIZE, Prepared, cases, original
from bench.live import schedule
from tests.test_bench import Fake


class PreparedControls(unittest.TestCase):
    def test_all_arms_use_the_same_question_and_vocabulary(self):
        for layout, arms in ARMS.items():
            tasks = cases(layout, SIZE, SEEDS[layout], FAMILIES[layout], 0)
            self.assertEqual(len(tasks), 48)
            self.assertEqual(sum(t.expected == HOLD for t in tasks), 12)
            self.assertEqual(len(list(schedule(tasks, arms, SEEDS[layout], 1))), 96 * len(arms))
            for t in tasks:
                self.assertEqual(t.mapping["brief"], original(t))
                self.assertEqual(set(t.mapping), set(arms))
                control = Prepared.prepare(t, "brief", None)[0]
                for arm in arms:
                    messages, label = Prepared.prepare(t, arm, None)
                    self.assertEqual(messages[:-1], control[:-1])
                    self.assertEqual(label, arm)
                    self.assertEqual(messages[-1]["content"], t.mapping[arm])
                    row = Prepared(
                        t, arm, Fake([t.expected.ref or "STOP"]), None, layout=layout
                    ).run()
                    self.assertTrue(row["passed"])

    def test_csv_control_and_generated_answers(self):
        for layout in ARMS:
            for t in cases(layout, SIZE, SEEDS[layout], FAMILIES[layout], 0):
                if layout in ("grids", "rowgrids"):
                    data = list(csv.DictReader(io.StringIO(t.mapping["csv"])))
                    source = [
                        {k: str(v).lower() if type(v) is bool else str(v) for k, v in r.items()}
                        for r in t.rows
                    ]
                    self.assertEqual(data, source)
                    needle = {
                        "builds": lambda r: r["outcome"] == "failed",
                        "delivery": lambda r: r["stage"] == "rollback",
                        "staff": lambda r, task=t: task.request.startswith(
                            f"Which team ID has its office in {r['office']}?"
                        ),
                        "metrics": lambda r: r["status_code"] == 429,
                    }[t.family]
                    ids = [r["id"] for r in t.rows if needle(r)]
                else:
                    term = {
                        "sequence": "event=retry",
                        "repeats": "ERROR",
                        "routine": "state=restored",
                        "incident": "ERROR",
                    }[t.family]
                    ids = [s.split("worker=")[1][0] for s in original(t).splitlines() if term in s]
                self.assertEqual(ids[-1] if ids else None, t.expected.ref)

    def test_only_archived_cases_are_supported(self):
        with self.assertRaises(ValueError):
            cases("grids", SIZE, 53, FAMILIES["grids"], 0)
