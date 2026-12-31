import unittest
from itertools import permutations
from unittest.mock import Mock

from bench.agents.grid import unpack
from bench.agents.study import collect
from bench.paths.projects import HIDDEN, PUBLIC, SCHEMA, TASKS, files, fixture
from bench.paths.report import analyze, replay
from bench.paths.sensitivity import sensitivity
from bench.paths.study import ARMS, MODELS, Project, schedule
from glyphwire._json import dump, load


class Paths(unittest.TestCase):
    def test_each_order(self):
        plans = list(schedule())
        self.assertEqual(len(plans), 36)
        for model in MODELS:
            orders = set()
            for task in TASKS:
                group = [p for p in plans if p["model"] == model and p["task"] == task]
                self.assertEqual([p["pos"] for p in group], [0, 1, 2])
                orders.add(tuple(p["arm"] for p in group))
            self.assertEqual(orders, set(permutations(ARMS)))

    def test_oracles(self):
        for name in SCHEMA:
            self.assertEqual(len({dump(fixture(name, s)) for s in PUBLIC + HIDDEN}), 20)
        for task in TASKS:
            w = Project(task, "full")
            for hidden in (False, True):
                self.assertEqual({r["report"] for r in w.tests(hidden) if not r["passed"]}, {task})
            w.files = files(w.project)
            for hidden in (False, True):
                self.assertTrue(all(r["passed"] for r in w.tests(hidden)))

    def test_exact_evidence(self):
        for task in TASKS:
            full = Project(task, "full").call("run_tests", {})
            for arm in ("paths", "source"):
                w = Project(task, arm)
                payload = load(w.call("run_tests", {}))
                if arm == "paths":
                    self.assertEqual(payload.pop("failing_paths"), [w.target])
                    self.assertFalse(w.read)
                else:
                    self.assertEqual(payload.pop("failing_files"), {w.target: w.files[w.target]})
                    self.assertEqual(w.read, {w.target})
                self.assertEqual(dump(unpack(dump(payload), PUBLIC, list(w.reports))), full)
                w.call("write_query", dict(path=w.target, sql=files(w.project)[w.target]))
                self.assertEqual(set(load(w.call("run_tests", {}))), set(payload))

    def record(self, plan, retry=False):
        w = Project(plan["task"], plan["arm"])

        def run(model, prompt, tools, base, dev, respond, max_calls):
            respond("run_tests", {})
            respond("read_file", dict(path=w.target))
            if retry:
                respond("write_query", dict(path=w.target, sql="SELECT missing FROM loans"))
                respond("run_tests", {})
            respond("write_query", dict(path=w.target, sql=files(w.project)[w.target]))
            respond("run_tests", {})
            n = 6 if retry else 4
            return dict(steps=[[60, 0]] * (n + 1), output=20, calls=n, seconds=5, reply="Done")

        return collect(Mock(session=run), plan, w, w.issue)

    def test_retries(self):
        row = self.record(next(schedule()), True)
        graded = replay(row)
        self.assertFalse(graded["first_correct"])
        self.assertTrue(graded["passed"])
        self.assertEqual(graded["writes"], 2)
        self.assertTrue(graded["log"][3]["errors"])
        row["actions"][0]["result"] = "changed"
        with self.assertRaises(ValueError):
            replay(row)

    def test_complete_schedule_and_checks(self):
        lines = [dump(self.record(plan)) for plan in schedule()]
        with self.assertRaises(ValueError):
            analyze(lines[1].encode())
        with self.assertRaises(ValueError):
            analyze(lines[0].encode())
        summary, rows = analyze("\n".join(lines).encode())
        self.assertTrue(all(r["first_correct"] for r in rows))
        for arm in ARMS:
            self.assertEqual(summary["totals"][arm]["passed"], 12)
        for comp in sensitivity(rows).values():
            self.assertEqual(comp["median_seconds_saved"], 0)
            self.assertEqual(comp["leave_one_issue_out_percent_saved"], dict.fromkeys(TASKS, 0))
        for model in summary["models"].values():
            self.assertFalse(model["paths_vs_full"]["gate"])
            self.assertFalse(model["source_vs_full"]["gate"])
            self.assertNotIn("gate", model["paths_vs_source"])
