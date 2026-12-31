"""Conditional Git evidence, local reference and matched-order invariants."""

import subprocess
import unittest
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory

from bench.adaptive.read import check_names, evaluate, oid, read
from bench.adaptive.study import ARMS, MODELS, packet, schedule
from glyphwire._json import load

NAMES = ["one", "two", "three", "four", "five", "six"]


class Adaptive(unittest.TestCase):
    def test_all_touch_masks_and_first_differences(self):
        for mask in range(256):
            hits = [i + 1 for i in range(8) if mask & (1 << i)]
            for first in range(9):
                idx = (mask + first) % 6
                name = NAMES[idx]
                activity = [[name] if i in hits else [] for i in range(1, 9)]
                review = [[name] if first and i >= first else [] for i in range(1, 9)]
                kind, text = packet((NAMES, review, activity), "adaptive")
                result = load(text)
                self.assertEqual(result["touches"][idx], hits)
                same = first == (hits[0] if hits else 0)
                self.assertEqual(kind, "touches" if same else "separate")
                if same:
                    self.assertNotIn("first_difference", result)
                else:
                    self.assertEqual(result["first_difference"][idx], first)

    def test_changed_before_window_and_reversion(self):
        states = [{"one": "A"}, {"one": "A", "two": "B"}] + [{"one": "A"}] * 7
        case, answer = evaluate(NAMES, states, {})
        self.assertEqual(answer[:2], [[1, 0, 0], [1, 2, 2]])
        self.assertEqual(packet(case, "adaptive")[0], "separate")
        case, answer = evaluate(NAMES, states, states[0])
        self.assertEqual(answer[:2], [[0, 0, 0], [1, 2, 2]])
        self.assertEqual(packet(case, "adaptive")[0], "touches")

    def test_incomplete_evidence(self):
        with self.assertRaises(ValueError):
            evaluate(NAMES, [{}] * 8, {})
        with self.assertRaises(ValueError):
            evaluate(NAMES, [{}] * 8 + [None], {})
        for bad in ([[]] * 7, [[]] * 9, [["a", "a"]] * 8, [["z", "a"]] * 8):
            with self.assertRaises(ValueError):
                packet((NAMES, bad, [[]] * 8), "adaptive")

    def test_paths_and_revisions(self):
        for bad in (
            ["x"] * 6,
            NAMES[:-1],
            *([p] + NAMES[1:] for p in ("", "..", "/a", "x/./z", "x//y", "x\0z", True)),
        ):
            with self.assertRaises(ValueError):
                check_names(bad)
        for bad in ("HEAD", "--help", "a" * 41, "a" * 63, "ab" * 32 + "~1"):
            with self.assertRaises(ValueError):
                oid(bad)
        for size in (40, 64):
            self.assertEqual(oid("f" * size), "f" * size)

    def test_literal_git_paths_and_missing_snapshots(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args):
                return subprocess.check_output(
                    [
                        "git",
                        "-c",
                        "user.name=Local",
                        "-c",
                        "user.email=test@example.invalid",
                        "-c",
                        "commit.gpgsign=false",
                        "-c",
                        "core.hooksPath=/dev/null",
                        *args,
                    ],
                    cwd=root,
                )

            git("init", "-q")
            git("commit", "--allow-empty", "-qm", "initial")
            names = ["*.md", "abc.md", "a b", "a\nb", "missing", "dir/item"]
            with self.assertRaises(ValueError):
                read(root, names, base=git("rev-parse", "HEAD").decode().strip())
            (root / "dir").mkdir()
            for i in range(1, 9):
                if i in (1, 6):
                    (root / "abc.md").write_text(str(i))
                if i == 2:
                    for name in (names[2], names[3], names[5]):
                        (root / name).write_text("x")
                if i == 5:
                    (root / names[5]).unlink()
                git("add", "-A")
                git("commit", "--allow-empty", "-qm", str(i))
            result, _ = read(root / "dir", names)
            self.assertEqual(
                result["answer"], [[0, 0, 0], [1, 2, 6], [2, 1, 2], [2, 1, 2], [0, 0, 0], [2, 2, 5]]
            )

    def test_balanced(self):
        rows = list(schedule())
        self.assertEqual(len(rows), 60)
        for model in MODELS:
            by_key = {(r["task_id"], r["arm"]): r["pos"] for r in rows if r["model"] == model}
            for a, b in combinations(ARMS, 2):
                self.assertEqual(sum(by_key[w, a] < by_key[w, b] for w in range(10)), 5)
