import unittest
from unittest.mock import Mock

from bench.agents.grid import choose, pack, unpack
from bench.agents.project import HIDDEN, PUBLIC, REPORTS, fixture, project
from bench.agents.report import compare, replay
from bench.agents.study import MODELS, pilot_schedule, schedule, trial
from bench.agents.workspace import Workspace, check, encode
from bench.evidence.client import Client
from glyphwire._json import dump, load


class Suite(unittest.TestCase):
    def test_schedule(self):
        plans = list(schedule())
        self.assertEqual(len(plans), 32)
        for m in MODELS:
            rows = [p for p in plans if p["model"] == m]
            self.assertEqual(sum(p["pos"] for p in rows if p["arm"] == "full"), 4)
            for task in REPORTS:
                pair = [p for p in rows if p["task"] == task]
                self.assertEqual([p["pos"] for p in pair], [0, 1])
                self.assertEqual({p["arm"] for p in pair}, {"full", "compact"})

    def test_cases(self):
        self.assertEqual(len({dump(fixture(i)) for i in PUBLIC + HIDDEN}), 16)
        for seeds in (PUBLIC, HIDDEN):
            for task in [None, *REPORTS]:
                rows = check(project(task), seeds)
                self.assertEqual(len(rows), len(seeds) * 8)
                self.assertEqual(
                    {r["report"] for r in rows if not r["passed"]}, {task} if task else set()
                )

    def test_grid_matches_frozen_encoder(self):
        for task in [None, *REPORTS]:
            rows = check(project(task), PUBLIC)
            full = encode(rows, "full")
            small = encode(rows, "compact")
            self.assertEqual(pack(rows, PUBLIC, list(REPORTS)), small)
            self.assertEqual(choose(full, PUBLIC, list(REPORTS), len), small)
            self.assertEqual(choose(full, PUBLIC, list(REPORTS), lambda text: 1), full)
            self.assertEqual(dump(unpack(small, PUBLIC, list(REPORTS))), full)

    def test_fallback(self):
        rows = check(project(None), PUBLIC)
        for bad in (
            rows[:-1],
            rows[::-1],
            rows * 2,
            {},
            None,
            [],
            *[
                [rows[0] | change, *rows[1:]]
                for change in (
                    {"passed": 1},
                    {"passed": None},
                    {"passed": False},
                    {"notes": "warning"},
                    {"fixture": True},
                    {"report": "other"},
                )
            ],
        ):
            text = dump(bad)
            self.assertEqual(choose(text, PUBLIC, list(REPORTS), len), text)

    def test_reject_invalid_envelope(self):
        p = load(encode(check(project("ledger"), PUBLIC), "compact"))
        for change in (
            {"reports": []},
            {"fixtures": [True, 2, 3, 4]},
            {"failures": p["failures"] * 2},
            {"all_other_pairs": "skipped"},
            {"failures": [p["failures"][0] | {"report": "other"}]},
        ):
            with self.assertRaises(ValueError):
                unpack(dump(p | change), PUBLIC, list(REPORTS))

    def test_pilot(self):
        plans = list(pilot_schedule())
        self.assertEqual(len(plans), 16)
        for plan in plans:
            w = Workspace(plan["task"], plan["arm"])
            data = load(w.call("run_tests", {}))
            self.assertEqual(data.pop("failing_files"), {w.target: w.files[w.target]})
            self.assertEqual(dump(data), Workspace(plan["task"], "compact").call("run_tests", {}))
            self.assertEqual(w.read, {w.target})
            w.call("write_query", dict(path=w.target, sql=project(None)[w.target]))
            self.assertNotIn("failing_files", load(w.call("run_tests", {})))

    def test_workspace(self):
        w = Workspace("ledger", "compact")
        for name in ("../schema.sql", "schema.sql", "new.sql"):
            self.assertNotEqual(w.call("write_query", dict(path=name, sql="SELECT 1")), "Saved")
        self.assertNotIn("orders", w.call("read_file", dict(path="../schema.sql")))
        self.assertNotIn("hidden", w.call("list_files", {}))
        self.assertFalse(w.grade()["green"])
        w.call("run_tests", {})
        w.call("read_file", dict(path=w.target))
        fix = dict(path=w.target, sql=project(None)[w.target])
        w.call("write_query", fix)
        self.assertFalse(w.grade()["green"])
        w.call("run_tests", {})
        self.assertEqual(
            w.grade(), dict(reproduced=True, read=True, scoped=True, green=True, hidden_failures=0)
        )
        w.call("write_query", fix)
        self.assertFalse(w.grade()["green"])
        w.call("write_query", dict(path="reports/daily.sql", sql="SELECT 1"))
        self.assertFalse(w.grade()["scoped"])

    def test_readonly_and_bounded(self):
        for sql in (
            "UPDATE customers SET region='w'",
            "PRAGMA user_version",
            "SELECT * FROM sqlite_master",
            "SELECT 1; SELECT 2",
            "SELECT random()",
            "SELECT count(*) FROM orders a, orders b, orders c, orders d, orders e, orders f",
        ):
            files = project(None)
            files["reports/activity.sql"] = sql
            rows = check(files, [1])
            self.assertIn("error", rows[0]["actual"], sql)
            self.assertTrue(all(r["passed"] for r in rows[1:]))


class Recording(unittest.TestCase):
    def test_replay(self):
        def run(model, prompt, tools, base, dev, respond, max_calls):
            respond("run_tests", {})
            path = "reports/daily.sql"
            respond("read_file", dict(path=path))
            respond("write_query", dict(path=path, sql=project(None)[path]))
            respond("run_tests", {})
            return dict(steps=[[50, 0]] * 5, output=20, calls=4, seconds=5, reply="Done")

        client = Mock(session=run)
        a, b = [trial(client, p) for p in list(schedule())[:2]]
        b["steps"].append([20, 0])
        rows = [replay(row, len) for row in (a, b)]
        self.assertTrue(all(r["passed"] for r in rows))
        self.assertTrue(compare(rows)["extra_turns"])
        self.assertFalse(compare(rows)["gate"])
        pilot = replay(trial(client, next(pilot_schedule())), len)
        self.assertEqual(pilot["repeated_reads"], 1)
        self.assertGreater(pilot["attachment_tokens"], pilot["path_only_tokens"])
        self.assertGreater(pilot["path_only_tokens"], 0)
        result = compare([*rows, pilot], "full", "source")
        self.assertNotIn("gate", result)
        self.assertEqual(result["verdict"], "exploratory")
        a["actions"][0]["result"] = "altered"
        with self.assertRaises(ValueError):
            replay(a, len)

    def test_reject_unexpected_tool_or_input(self):
        for tool, args in (("other", {}), ("review", {"a": "b"})):
            c = Mock()
            c.session = Client.session.__get__(c)
            c._turn = Client._turn.__get__(c)
            c.request.side_effect = [
                dict(model="m", isolatedDynamicTools=True, thread=dict(id="t")),
                dict(turn=dict(id="u")),
            ]
            c.receive.return_value = dict(
                id=8,
                method="item/tool/call",
                params=dict(threadId="t", turnId="u", tool=tool, arguments=args),
            )
            provide = Mock()
            with self.assertRaises(RuntimeError):
                Client.trial(c, "m", "x", provide)
            provide.assert_not_called()
