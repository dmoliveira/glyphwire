"""Offline invariants of the upstream repair experiment. Never execute proposed edits."""

import ast
import json
import unittest
from collections import Counter
from unittest.mock import patch

from bench.upstream.catalog import OUT, TASKS, read
from bench.upstream.grade import grade
from bench.upstream.patches import apply, function, identity, inspect
from bench.upstream.report import score
from bench.upstream.study import ARMS, MODELS, PINS, PROBES, evidence, question, schedule


class Upstream(unittest.TestCase):
    def test_sources_and_failures(self):
        before = read("preflight")
        self.assertEqual(set(TASKS), set(PINS))
        self.assertEqual(len(set(r["repo"] for r in PINS.values())), 5)
        self.assertEqual(sum(len(item["tests"]) for item in before.values()), 148)
        self.assertEqual(sum(len(item["before"]) for item in before.values()), 23)
        self.assertEqual(sum(map(len, PROBES.values())), 27)
        for key, spec in PINS.items():
            self.assertTrue(spec["fix"].startswith(TASKS[key][1]))
            self.assertEqual(len(spec["parent"]), 40)
            self.assertEqual(before[key]["after"], [])
            self.assertTrue(before[key]["before"])
            for _, expected, actual in PROBES[key]:
                self.assertNotEqual(json.dumps(expected), json.dumps(actual))

    def test_group_round_trip(self):
        mixed = [[i, v, "x" * 30] for i, v in enumerate([1, 1, True, True, [], [], 1, 1])]
        for rows in [mixed, mixed[:1], *PROBES.values()]:
            label, data = evidence(rows, True).split("\n")
            cases = json.loads(data)
            if label.startswith("Cases [inputs,"):
                cases = [[x, y, z] for xs, y, z in cases for x in xs]
            self.assertEqual(json.dumps(cases), json.dumps(rows))
            self.assertLessEqual(
                len(evidence(rows, True).encode()), len(evidence(rows, False).encode())
            )

    def test_body_view_preserves_executable_tree_on_pinned_inputs(self):
        for key in TASKS:
            source = function(PINS[key]["snippet"]["body"])
            if ast.get_docstring(source) is not None:
                del source.body[0]
            lines = question(key, "body").splitlines()[3:]
            nums = [int(line.split("|")[0]) for line in lines]
            self.assertEqual(nums, sorted(set(nums)))
            view = function("\n".join(line.split("|", 1)[1] for line in lines))
            self.assertEqual(ast.dump(source), ast.dump(view))
        self.assertEqual(len({question("bucket", a) for a in ARMS}), 1)
        self.assertEqual(
            [k for k in TASKS if question(k, "whole") == question(k, "body")], ["width", "bucket"]
        )

    def test_balance_and_reversal(self):
        first = list(schedule())
        self.assertEqual(len(first), 80)
        self.assertEqual(
            Counter((r["arm"], r["pos"]) for r in first),
            {(a, p): 5 for a in ARMS for p in range(4)},
        )

        def order(records):
            return [
                (p["task"], p["model"], p["arm"]) for p in records if p["arm"] in ("whole", "body")
            ]

        self.assertEqual(len(set(order(first))), len(TASKS) * len(MODELS) * 2)
        self.assertEqual(order(first)[::-1], order(schedule(True)))

    def test_edit_parser(self):
        good = '[[527,"    next(inposed, None)"]]'
        self.assertIn("next(inposed, None)", apply("empty", good))
        self.assertEqual(inspect("empty", good)["patch"], identity(apply("empty", good)))
        for bad in (
            [],
            {},
            [1],
            [[True, ""]],
            [[527, 1]],
            [[520, ""]],
            [[522, ""]],
            [[529, ""]],
            [[527, ""], [527, ""]],
            [[527, "    oops("]],
            [[528, "    return it\ndef other(): pass"]],
            [[528, "    return it\r"]],
        ):
            with self.assertRaises(ValueError):
                apply("empty", json.dumps(bad))

    def test_review_required_before_execution(self):
        with patch("bench.upstream.grade.program") as runner:
            with self.assertRaisesRegex(ValueError, "review required"):
                grade(next(schedule()), {"reply": '[[527,"    next(inposed, None)"]]'}, set())
            runner.assert_not_called()

    def test_grade_binding(self):
        p = next(schedule())
        r, g = [
            json.loads((OUT / f"{f}.jsonl").read_text().splitlines()[0])
            for f in ("trials", "grades")
        ]
        approved = set(read("reviewed"))
        self.assertTrue(score(p, r, g, approved)["passed"])
        for change in (
            {"prompt": "x"},
            {"model": "other"},
            {"steps": [[1, 2]]},
            {"output": False},
            {"reply": "[]"},
            {"calls": 1},
        ):
            with self.assertRaises(ValueError):
                score(p, r | change, g, approved)
        for change in (
            {"failed": ["made up"]},
            {"tests": 0},
            {"reply_hash": "x"},
            {"seconds": -1},
            {"patch": None},
        ):
            with self.assertRaises(ValueError):
                score(p, r, g | change, approved)

    def test_padding_counterexample(self):
        data = read("extra")
        self.assertEqual(sum(len(d["reference"]) for d in data.values()), 145)
        row = next(
            r
            for r in read("summary")["rows"]
            if r["task"] == "padding" and r["arm"] == "both" and "terra" in r["model"]
        )
        self.assertTrue(row["passed"])
        padding = data["padding"]
        diffs = padding["variants"][row["patch"]]
        self.assertEqual(len(diffs), 8)
        self.assertTrue(all(None in padding["reference"][r["index"]][0][0] for r in diffs))
        self.assertEqual(padding["reference"], read("repeat-extra")["padding"]["reference"])

    def test_fallback_charges_an_extra_session_and_preserves_originals(self):
        from bench.upstream.audit import analyze

        a, b = read("summary"), read("replication")
        original = json.dumps([a, b])
        data = analyze(a, b)
        self.assertEqual(json.dumps([a, b]), original)
        for policy, tokens, extra in (
            ("fallback", 16729, "integer/gpt-6-luna"),
            ("full_first", 24848, "iterator/gpt-6.1-terra"),
        ):
            one, two = data[policy]
            self.assertEqual(one["policy"]["turns"] + two["policy"]["turns"], 41)
            self.assertEqual(one["policy"]["tokens"] + two["policy"]["tokens"], tokens)
            self.assertEqual(one["policy"]["passed"] + two["policy"]["passed"], 40)
            self.assertEqual(two["comparison"]["extra_requests"], [extra])
        self.assertFalse(b["repeatable"])
        self.assertFalse(b["speed"])
        self.assertFalse(a["quality_and_tokens"])
        self.assertEqual(data["totals"]["all"], 112)
        self.assertEqual(data["totals"]["visible"], 120)

    def test_examples_cannot_substitute_for_grades(self):
        from bench.upstream.audit import evidence

        rows = read("summary")["rows"]
        extra = read("extra")
        example = read("visible")
        scores = evidence(rows, extra, example)
        self.assertTrue(all(scores[r["patch"]]["visible"] for r in rows if not r["passed"]))
        del extra[rows[0]["task"]]["variants"][rows[0]["patch"]]
        with self.assertRaisesRegex(ValueError, "incomplete coverage"):
            evidence(rows, extra, example)
