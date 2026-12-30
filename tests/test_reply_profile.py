import unittest
from collections import Counter
from dataclasses import replace

from bench import profile_cases
from bench.finish_cases import SYSTEM_ECHO, SYSTEM_REFERENCE
from examples.reply_profile import PROMPTS, Trial, choose, finish


class ReplyProfile(unittest.TestCase):
    def test_clean_only(self):
        cases = [Trial("one", "answer", "A", 20), Trial("two", "missing", "M", 20)]
        small = [replace(c, tokens=12) for c in cases]
        bad = [replace(c, code="H") for c in cases]
        self.assertEqual(choose(dict(reference=cases, echo=small)), "echo")
        self.assertEqual(choose(dict(reference=cases, echo=bad)), "reference")
        self.assertIsNone(choose(dict(reference=bad, echo=bad)))
        for probe in [
            [],
            cases[:1],
            cases + cases,
            [replace(cases[0], tokens=0), cases[1]],
            [replace(cases[0], key="x"), cases[1]],
        ]:
            with self.assertRaises(ValueError):
                choose(dict(reference=cases, echo=probe))

    def test_respects_hold(self):
        self.assertEqual(PROMPTS, dict(reference=SYSTEM_REFERENCE, echo=SYSTEM_ECHO))
        expected = {"status": "answer", "value": "M"}
        for method in PROMPTS:
            for choice in ("H", "M", "A", False):
                calls = []

                def provider(*args, seen=calls, word=choice):
                    seen.append(args)
                    return word, "stop"

                result = finish(expected, method, provider)
                self.assertEqual(len(calls), 1)
                self.assertEqual(result["status"], "answer" if choice == "A" else "defer")
                self.assertEqual(calls[0][1], "A" if method == "echo" else "answer")
        self.assertEqual(
            finish(expected, None, lambda *_: self.fail("method required"))["status"], "defer"
        )

    def test_disjoint_balanced(self):
        tasks = profile_cases.cohorts()["new"]
        self.assertEqual(len({t.request for t in tasks}), 600)
        counts = Counter((t.family, bool(t.expected.ref)) for t in tasks)
        self.assertEqual(len(counts), 8)
        self.assertEqual(set(counts.values()), {75})
