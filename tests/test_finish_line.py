"""Offline checks for the bounded Python repair experiment."""

import json
import unittest
from collections import Counter
from itertools import product

from bench.finish_line import audit, public, report, study
from bench.finish_line.__main__ import demonstrate
from bench.finish_line.cases import BUGS, TASKS, check, source
from glyphwire._json import dump, load


class Repairs(unittest.TestCase):
    def setUp(self):
        self.names = ("_factor", "lookup")
        self.correct = [[k, *source(k).fix] for k in self.names]

    def workspace(self, read=True):
        ws = study.Workspace({"arm": "both"}, self.names)
        if read:
            ws.call("read", dict(names=",".join(self.names)))
        return ws

    def test_pinned(self):
        pins = public.inspect_pins()
        self.assertEqual(set(pins), set(BUGS))
        self.assertEqual(len({r["file"] for r in pins.values()}), 9)
        self.assertEqual(Counter(n for t in TASKS.values() for n in t), Counter(list(BUGS)))

    def test_broken_red_and_repaired_green(self):
        for name, hidden in product(BUGS, (True, False)):
            s = source(name)
            self.assertTrue(check(name, s.broken, hidden)[1])
            fn, body = s.choices[s.fix]
            self.assertEqual(body, s.original)
            self.assertEqual(check(name, fn, hidden)[1], [])

    def test_reversed_and_balanced(self):
        schedules = [list(study.schedule(arms=a)) for a in (study.ARMS, study.REPEAT)]
        self.assertEqual(list(map(len, schedules)), [64, 32])
        for plan in schedules:
            counts = Counter((p["arm"], p["pos"], p["model"]) for p in plan)
            self.assertEqual(len(set(counts.values())), 1)
        for task, model in product(TASKS, study.MODELS):
            before, after = [
                [
                    p["arm"]
                    for p in plan
                    if p["task"] == task and p["model"] == model and p["arm"] in study.REPEAT
                ]
                for plan in schedules
            ]
            self.assertEqual(before, after[::-1])

    def test_failures_recover_duplicates_and_json_types(self):
        rows = [["x", "yes", "no", x] for x in (True, 1, 1.0, 0, None, 1, 1)]
        groups = load(study.diagnostic(rows, True).splitlines()[1])
        self.assertEqual(
            dump([[*prefix, case] for *prefix, items in groups for case in items]), dump(rows)
        )

    def test_read_required_and_closed(self):
        ws = self.workspace(False)
        self.assertIn("Invalid", ws.read("lookup,unknown"))
        self.assertFalse(ws.seen)
        ws.read("lookup")
        self.assertTrue(ws.submit(dump(self.correct)).startswith("FAIL"))
        self.assertEqual(ws.submit(dump(self.correct)), "Submission closed")
        self.assertFalse(ws.changes)

    def test_invalid_atomic(self):
        a, b = self.correct
        for patch in (
            [],
            [a],
            [a, a],
            [b, a, b],
            [a, ["lookup", True, "!=", "=="]],
            [a, ["lookup", 43, "!=", "arbitrary"]],
            [a, ["lookup", 43, "==", "!="]],
            [a, ["other", 43, "!=", "=="]],
            [a, None],
            {},
            None,
        ):
            ws = self.workspace()
            self.assertEqual(ws.grade(dump(patch))["status"], "invalid")
            self.assertEqual(ws.changes, {})

    def test_valid_and_failed_reuse(self):
        ws = self.workspace()
        self.assertTrue(ws.grade(dump(self.correct[::-1]))["exact"])
        self.assertEqual(ws.submit("[]"), "Submission closed")
        self.assertEqual(set(ws.changes), set(self.names))

    def test_invalid_reply(self):
        for raw in (repr(self.correct), " " * 2049, "garbage", dump(self.correct) + "..."):
            self.assertEqual(self.workspace().grade(raw)["status"], "invalid")

    def test_public_success_can_fail_hidden(self):
        self.correct[-1][-1] = ">="
        grade = self.workspace().grade(dump(self.correct))
        self.assertEqual(grade["status"], "green")
        self.assertFalse(grade["passed"])
        self.assertGreater(grade["failures"], 0)

    def test_extra_checks(self):
        for key in audit.PROBES:
            self.assertEqual(audit.witnesses(key, source(key).fn)["failed"], 0)
        test = demonstrate("_valid_value", '[["_valid_value",16,"!=","<="]]')
        self.assertTrue(test["grade"]["passed"])
        self.assertEqual(test["probes"]["example"], (1, 1, 2))
        self.assertEqual(test["result"], "defer")
        self.assertEqual(demonstrate("_valid_value", None)["result"], "verified")

    def test_accounting_and_replay(self):
        class Fake:
            def __init__(self):
                self.count = 0

            def session(self, model, question, tools, system, dev, callback, **kwargs):
                callback("read", dict(names="_columns"))
                self.count += 1
                reply = "[]" if self.count == 1 else dump([["_columns", *source("_columns").fix]])
                return dict(
                    steps=[[30, 0], [55, 10]], output=10, calls=1, reply=reply, seconds=1e-9
                )

        p = dict(model=study.MODELS[0], task="_columns", arm="final", pos=0)
        r = study.trial(Fake(), p, ("_columns",))
        row = report.score(r, p, ("_columns",))
        self.assertTrue(row["passed"])
        self.assertFalse(row["first_correct"])
        self.assertEqual((row["turns"], row["cached"], row["tokens"]), (4, 20, 190))
        for key in ("grade", "trace", "steps", "prompt"):
            altered = json.loads(dump(r))
            altered["sessions"][0][key] = [] if key != "prompt" else "bad"
            with self.assertRaises(ValueError):
                report.score(altered, p, ("_columns",))


if __name__ == "__main__":
    unittest.main()
