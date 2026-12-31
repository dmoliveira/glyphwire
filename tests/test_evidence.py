"""Guard the model benchmark's evidence, grading and accounting."""

import unittest
from collections import Counter
from itertools import permutations
from unittest.mock import patch

from bench.evidence.client import MODELS, usage_steps
from bench.evidence.report import compare, score, verify
from bench.evidence.study import ARMS, WINDOWS, evidence, expected, schedule
from glyphwire._json import dump, load

CASE = (
    ["b", "a", "a.py"],
    [["a", "other"], ["b"], [], [], [], [], [], ["b"]],
    [["a", "other"], ["a", "b"], ["b"], [], [], [], [], ["b"]],
)
WANT = [[2, 3, 8], [1, 2, 2], [0, 0, 0]]


def observation(reply, arm="full", calls=1):
    return score(
        dict(
            task_id=0,
            pos=ARMS.index(arm),
            arm=arm,
            reply=reply,
            calls=calls,
            steps=[[30, 0], [60, 5]],
            output=13,
            seconds=1.1,
        ),
        WANT,
    )


class Evidence(unittest.TestCase):
    def test_reversion_and_missing_path(self):
        self.assertEqual(expected(CASE), WANT)
        payload = load(evidence(CASE, "bits"))
        self.assertEqual(
            payload["pairs"], [["01000001", "01100001"], ["10000000", "11000000"], ["00000000"] * 2]
        )
        self.assertIn("other", evidence(CASE, "full"))
        self.assertNotIn("other", evidence(CASE, "filtered"))
        with self.assertRaises(ValueError):
            evidence(CASE, "fuzzy")

    def test_source(self):
        trees = [{}, {"a": 1}, {"b": 1}, {}, {}, {}, {}, {}, {"b": 2}]
        with patch("bench.evidence.report.tree", side_effect=trees):
            verify(0, CASE)
        with (
            patch("bench.evidence.report.tree", side_effect=[{}] * 9),
            self.assertRaises(ValueError),
        ):
            verify(0, CASE)

    def test_arms_balanced(self):
        trials = list(schedule())
        self.assertEqual(len(trials), 36)
        for model in MODELS:
            orders = [
                tuple(r["arm"] for r in trials if r["task_id"] == w and r["model"] == model)
                for w in WINDOWS
            ]
            self.assertEqual(Counter(orders), Counter(permutations(ARMS)))

    def test_grade(self):
        self.assertTrue(observation(dump(WANT))["passed"])
        for answer in (
            dump(WANT[::-1]),
            dump(WANT) + ".",
            dump(WANT[:-1]),
            dump([WANT[0], [True, 2, 2], WANT[2]]),
            dump([WANT[0], [1.0, 2, 2], WANT[2]]),
        ):
            self.assertFalse(observation(answer)["passed"])
        for calls in (0, 2):
            self.assertFalse(observation(dump(WANT), calls=calls)["passed"])

    def test_usage(self):
        def step(a, b, c):
            return dict(inputTokens=a, cachedInputTokens=b, outputTokens=c)

        first = dict(total=step(21, 0, 7), last=step(21, 0, 7))
        second = dict(total=step(72, 10, 20), last=step(51, 10, 13))
        self.assertEqual(
            usage_steps([first, first, second]), dict(steps=[[21, 0], [51, 10]], output=20)
        )
        for updates in ([], [second]):
            with self.assertRaises(ValueError):
                usage_steps(updates)

    def test_lost_row_and_no_shared_success(self):
        a = observation(dump(WANT))
        b = observation(dump(WANT[::-1]), "bits")
        result = compare([a, b], "full", "bits")
        self.assertEqual(result["lost_rows"], [[0, 0], [0, 2]])
        self.assertFalse(result["speed_gate"])

    def test_extra_request(self):
        a = observation(dump(WANT))
        b = observation(dump(WANT), "filtered")
        b.update(turns=3, session_prompts=[[[10, 0], [20, 0], [60, 5]]])
        result = compare([a, b], "full", "filtered")
        self.assertTrue(result["extra_turns"])
        self.assertFalse(result["speed_gate"])
