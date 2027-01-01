import unittest
from collections import Counter

from bench.routing23 import joint
from bench.routing23.index import OUT, read, route
from bench.routing23.report import describe, totals
from bench.routing23.study import IDS, TASKS, answer, proposal, schedule, scored, selection, target
from glyphwire._json import dump


class Routing(unittest.TestCase):
    def test_schedule(self):
        jobs = list(schedule())
        self.assertEqual(len(jobs), 48)
        self.assertEqual(
            set(Counter((m["task"], m["model"], m["arm"]) for m, _, _ in jobs).values()), {1}
        )
        for m, p, o in jobs:
            self.assertEqual(len({v["file"] for v in o}), 3)
            self.assertIn(target(m["task"], o), IDS)
            self.assertIn(TASKS[m["task"]]["example"], p)
            for j, v in zip(IDS, o, strict=True):
                self.assertEqual(v["src"] in p, j == m["given"])

    def test_read(self):
        opts = read()["slice"]
        self.assertEqual(selection("C, A"), ["C", "A"])
        for bad in ("", "A,", "AB", "A,../secret", "a"):
            self.assertEqual(selection(bad), [])
            self.assertNotIn("|", answer(opts, bad))

    def test_ambiguous(self):
        t = dict(example="f(3)", issue="broken")
        self.assertEqual(route(t, [dict(file=x, symbol="f") for x in ("a", "b")]), (0, False))
        self.assertEqual(
            route(t, [dict(file="a", symbol="g"), dict(file="b", symbol="f")]), (1, True)
        )

    def test_evidence(self):
        o = read()["intersection"]
        r = dict(
            task="intersection", given="", reads=[], reply=dump(["A", [[916, "    return []"]]])
        )
        self.assertEqual(proposal(r, o), "[]")
        self.assertNotEqual(proposal(r | dict(reads=["B,A"]), o), "[]")
        for invalid in (
            "null",
            "{}",
            "unstructured",
            dump(["B", [[916, "    return []"]]]),
            dump(["A", [[892, ""]]]),
        ):
            self.assertEqual(proposal(r | dict(given="A", reply=invalid), o), "[]")

    def test_recovery_charged(self):
        r = dict(
            task="slice",
            model="example",
            given="B",
            reads=["C", "C"],
            steps=[[200, 0], [400, 100], [600, 200]],
            calls=2,
            output=60,
            passed=False,
            seconds=13,
            arm="eager",
        )
        row = describe(r, read()["slice"])
        self.assertTrue(row["recovered"])
        self.assertFalse(row["correct"])
        self.assertEqual(row["excerpts"], 3)
        self.assertEqual(totals([row])["tokens"], 1260)

    def test_recorded(self):
        self.assertEqual(len(list(scored(OUT))), 48)
        self.assertEqual(len(list(joint.scored())), 12)
        for m, _, _ in joint.jobs(OUT):
            self.assertEqual(len(m["task"].split(",")), 2)
            self.assertEqual(bool(m["given"]), m["arm"] == "selective")

    def test_extension_failures_are_not_silently_repaired(self):
        from bench.routing23.diagnostic import replay

        for name in ("joint", "bundle"):
            rejected = [r for r, patch in joint.proposals(OUT, name) if not patch]
            self.assertEqual(len(rejected), 1)
            self.assertEqual(rejected[0]["task"], "intersection,truncate")
            self.assertIn(rejected[0]["reply"][-1], ("]", "\\"))
        replay(OUT)

    def test_report(self):
        from bench.routing23.report import analyze

        result = analyze()
        self.assertEqual(result["routing"]["weak-miss"]["read_target"], 12)
        self.assertEqual(result["eager"]["lost"], ["boundary/gpt-6-luna"])
        self.assertFalse(result["selective"]["lost"])
        self.assertEqual(result["joint"]["candidate"]["duplicates"], 5)
        self.assertEqual(result["bundle"]["candidate"]["passed"], 4)
