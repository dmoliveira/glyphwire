import unittest

from bench.source_cost import report, schedule, verify


class SourceTiming(unittest.TestCase):
    def setUp(self):
        self.tasks = [(str(i), (), {"status": "defer" if i == 1 else "answer"}) for i in range(3)]
        self.rows = [
            dict(
                task=task,
                sweep=sweep,
                order=order[0],
                outcome=expected["status"],
                baseline=100,
                candidate=50,
                baseline_cpu=90,
                candidate_cpu=40,
            )
            for task, _, expected, sweep, order in schedule(self.tasks)
        ]

    def test_balanced(self):
        verify(self.rows, self.tasks)
        for left, right in zip(self.rows[:3], reversed(self.rows[3:]), strict=True):
            self.assertEqual(left["task"], right["task"])
            self.assertNotEqual(left["order"], right["order"])
        self.rows[0]["candidate"] = 110
        out = report(self.rows, "")
        self.assertEqual((out["n"], out["slower"], out["saved_pct"]), (6, 1, 40.0))
        self.assertEqual(report(self.rows, "_cpu")["slower"], 0)

    def test_keep_all_rows(self):
        for broken in (
            self.rows[1:],
            self.rows + [self.rows[0]],
            self.rows[::-1],
            [self.rows[1], *self.rows[1:]],
        ):
            with self.assertRaises(ValueError):
                verify(broken, self.tasks)

    def test_changed_metadata(self):
        for change in (
            dict(task="other"),
            dict(sweep=1),
            dict(sweep=False),
            dict(order="both"),
            dict(outcome="defer"),
            dict(baseline=-1),
            dict(candidate=True),
            dict(baseline_cpu=1.5),
            dict(candidate_cpu=None),
        ):
            with self.assertRaises(ValueError):
                verify([self.rows[0] | change, *self.rows[1:]], self.tasks)
