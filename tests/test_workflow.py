"""Deterministic CI cases and matched tool choices without SDK or model dependencies."""

import copy
import json
import unittest
from pathlib import Path

from bench.ci_tool import SUITES, answer
from bench.live import generate_cases, schedule
from bench.workflow import ARMS, SEED, digest, grade, packet, verify_turns
from glyphwire.labels import restore_labels

ROOT = Path(__file__).resolve().parents[1]


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = generate_cases("workflow", 24, SEED, SUITES, 0)
        cls.data = {str(t.build): t.rows for t in cls.cases}

    def test_inventory_and_schedule(self):
        self.assertEqual(len(self.data), 48)
        self.assertEqual(sum(t.target == "STOP" for t in self.cases), 12)
        plan = list(schedule(self.cases, ARMS, SEED, 1))
        self.assertEqual(len(plan), 288)
        for task in self.cases:
            positions = [[(a, p) for t, a, r, p in plan if r == i and t == task] for i in (0, 1)]
            self.assertEqual(positions[0], [(k, 2 - v) for k, v in reversed(positions[1])])
            self.assertEqual(sorted(k for k, v in positions[0]), sorted(ARMS))

    def test_equivalent_oracles(self):
        for task in self.cases:
            original = packet(task, "brief", len)
            self.assertEqual(restore_labels(packet(task, "wire", len)), original)
            columns, *lines = packet(task, "tsv", len).splitlines()
            rows = [dict(zip(columns.split("\t"), r.split("\t"), strict=True)) for r in lines]
            self.assertEqual(rows, task.rows[task.family + "_log"])
            failed = [row["id"] for row in rows if row["result"] == "failed"]
            self.assertEqual(failed, [] if task.target == "STOP" else [task.target])

    def test_reject_invented_or_unsupported_arguments(self):
        task = self.cases[0]
        for args in (
            None,
            {},
            {"build": str(task.build)},
            {"build": True},
            {"build": task.build, "path": "src/file.py"},
            {"build": -1},
        ):
            self.assertEqual(answer(self.data, "unit_log", args, False), "Unknown suite or build")
        self.assertEqual(
            answer(self.data, "unknown", {"build": task.build}, False), "Unknown suite or build"
        )

    def test_grading_requires_right_verified_read(self):
        task = self.cases[0]
        ok = {"tool": "unit_log", "arguments": {"build": task.build}, "success": True}
        self.assertEqual(grade(task, [ok], task.target, ""), ("pass", False, False))
        self.assertEqual(grade(task, [], task.target, "")[0], "missing_read")
        self.assertEqual(grade(task, [ok], task.target, "turn_limit")[0], "turn_limit")
        self.assertEqual(grade(task, [ok], task.target + " failed", "")[0], "invalid")
        for extra in ({"tool": "roundtrip_log"}, {"arguments": {"build": -1}}, {"success": False}):
            self.assertEqual(grade(task, [ok, ok | extra], task.target, "")[0], "wrong_read")
        missing = next(t for t in self.cases if t.target == "STOP")
        self.assertTrue(grade(missing, [], "F", "")[2])
        self.assertFalse(grade(missing, [], "STOP", "")[2])

    def test_archive_detects_changes(self):
        rows = ROOT / "results/workflow/observations.jsonl"
        with rows.open() as stream:
            row = next(v for v in map(json.loads, stream) if v["arm"] == "wire" and v["passed"])
        t = next(t for t in self.cases if t.key == row["task_id"])
        verify_turns(t, row, self.data, len)
        for key in ("prompt", "read", "grade", "usage", "response"):
            r = copy.deepcopy(row)
            if key == "prompt":
                turn = r["trace"][-1]
                turn["request"]["messages"][-1]["content"][0]["text"] = "different tool text"
                turn["prompt_sha256"] = digest(turn["request"])
            elif key == "read":
                r["reads"][0]["arguments"]["build"] += 1
            elif key == "grade":
                r["passed"] = False
            elif key == "usage":
                r["prompt_tokens"] += 1
            else:
                r["trace"][-1]["response"] = "wrong"
            with self.assertRaises(ValueError, msg=key):
                verify_turns(t, r, self.data, len)
