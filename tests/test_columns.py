import sqlite3
import unittest
from collections import Counter
from contextlib import closing
from unittest.mock import Mock

from bench.agents.grid import unpack
from bench.agents.study import collect
from bench.columns.projects import HIDDEN, PUBLIC, REPORTS, SCHEMA, TASKS, files, fixture
from bench.columns.report import analyze, replay
from bench.columns.study import ARMS, MODELS, Project, columns, schedule
from glyphwire._json import dump, load


class Columns(unittest.TestCase):
    def test_balanced_by_project_model_and_need(self):
        plans = list(schedule())
        self.assertEqual(len(plans), 32)
        self.assertEqual(len({(r["task"], r["model"], r["arm"]) for r in plans}), 32)
        for model in MODELS:
            first = [r for r in plans if r["model"] == model and r["pos"] == 0]
            for arm in ARMS:
                tasks = [r["task"] for r in first if r["arm"] == arm]
                self.assertEqual(Counter(TASKS[t] for t in tasks), dict.fromkeys(SCHEMA, 2))
                self.assertEqual(sum(REPORTS[TASKS[t]][t][-1] is None for t in tasks), 1)
        for t in TASKS:
            self.assertEqual(
                {r["arm"] for r in plans if r["task"] == t and r["pos"] == 0}, set(ARMS)
            )

    def test_oracles(self):
        for table in SCHEMA:
            self.assertEqual(len({dump(fixture(table, s)) for s in PUBLIC + HIDDEN}), 20)
        for task in TASKS:
            w = Project(task, "columns")
            for hidden in (False, True):
                self.assertEqual({r["report"] for r in w.tests(hidden) if not r["passed"]}, {task})
            w.files = files(w.table)
            for hidden in (False, True):
                self.assertTrue(all(r["passed"] for r in w.tests(hidden)))

    def test_only_difference_is_declared_names(self):
        for task, table in TASKS.items():
            a, b = [Project(task, arm) for arm in ARMS]
            base = a.call("run_tests", {})
            packet = load(b.call("run_tests", {}))
            with closing(sqlite3.connect(":memory:")) as db:
                db.executescript(SCHEMA[table])
                names = [c[0] for c in db.execute(f"SELECT * FROM {table} LIMIT 0").description]
                self.assertEqual(columns(db, table), names)
                with self.assertRaises(ValueError):
                    columns(db, "other")
            self.assertEqual(packet.pop("columns"), {table: names})
            self.assertEqual(dump(packet), base)
            self.assertEqual(packet.pop("failing_paths"), [b.target])
            self.assertEqual(unpack(dump(packet), PUBLIC, list(b.reports)), a.tests(False))
            self.assertFalse(b.read)
            missing = REPORTS[table][task][-1]
            if missing:
                self.assertIn(missing, names)
                self.assertNotIn(missing, b.files[b.target])
            for w in (a, b):
                w.call("write_query", dict(path=w.target, sql=files(table)[w.target]))
            self.assertEqual(a.call("run_tests", {}), b.call("run_tests", {}))
            self.assertNotIn("columns", load(b.call("run_tests", {})))

    def record(self, plan, retry=False):
        w = Project(plan["task"], plan["arm"])

        def run(model, prompt, tools, base, dev, respond, max_calls):
            respond("run_tests", {})
            respond("read_file", dict(path=w.target))
            if retry:
                respond("write_query", dict(path=w.target, sql=f"SELECT absent FROM {w.table}"))
                respond("run_tests", {})
            respond("write_query", dict(path=w.target, sql=files(w.table)[w.target]))
            respond("run_tests", {})
            n = 6 if retry else 4
            return dict(steps=[[60, 0]] * (n + 1), output=20, calls=n, seconds=5, reply="Done")

        return collect(Mock(session=run), plan, w, w.issue)

    def test_recovery_and_result_digests(self):
        row = self.record(next(schedule()), True)
        graded = replay(row)
        self.assertTrue(graded["unknown_column"])
        self.assertFalse(graded["first_correct"])
        self.assertTrue(graded["passed"])
        self.assertEqual(graded["extra_writes"], 1)
        row["actions"][0]["result"] = "damaged"
        with self.assertRaises(ValueError):
            replay(row)

    def test_paired_audit(self):
        lines = [
            dump(self.record(p, p["task"] == "loads" and p["arm"] == "paths")) for p in schedule()
        ]
        for incomplete in (lines[:-1], lines[::-1]):
            with self.assertRaises(ValueError):
                analyze("\n".join(incomplete).encode())
        summary, rows = analyze("\n".join(lines).encode())
        self.assertEqual(len(rows), 32)
        self.assertEqual(summary["totals"]["columns"]["first_correct"], 16)
        self.assertEqual(summary["by_need"]["absent"]["totals"]["paths"]["first_correct"], 10)
        for model in summary["models"].values():
            self.assertEqual(model["first_wins"], ["loads"])
            self.assertFalse(model["first_losses"])
            self.assertFalse(model["gate"])
