import unittest
from collections import Counter
from copy import deepcopy

from bench.audit import Replay
from bench.finish_cases import fingerprint
from bench.job_replies import ARMS, TOOL, cases, decide, messages, sequence, unchecked
from bench.job_report import SIZES, replay
from bench.job_server import call
from glyphwire._json import dump


class JobReplies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = cases()
        cls.pick = {t.kind: t for t in cls.items}

    def test_coverage_and_reversal(self):
        self.assertEqual(Counter(t.kind for t in self.items), SIZES)
        seen = {}
        for t, meta in sequence(self.items):
            seen[t.key, meta["arm"], meta["rep"]] = meta["pos"]
        self.assertEqual(len(seen), 3600)
        for t in self.items:
            for arm in ARMS:
                self.assertEqual(seen[t.key, arm, 0] + seen[t.key, arm, 1], 2)
            if t.kind == "ambiguous":
                for arm in ARMS:
                    self.assertEqual(decide(None, t, arm, dump(t.result)), (t.result, []))
                continue
            a = messages(t, "literal", t.result)
            b = messages(t, "pointer", t.result)
            self.assertEqual(a[:-1], b[:-1])
            self.assertEqual(a[1]["content"], t.request)
            self.assertEqual(a[-1]["content"], str(t.result.get("value", "M")))
            self.assertEqual(b[-1]["content"], "M" if t.kind == "missing" else "A")

    def test_model_completion_and_replay(self):
        for kind in ("zero_count", "id", "positive_count", "missing"):
            t = self.pick[kind]
            tool = dump(t.result)
            for arm in ("literal", "pointer"):
                wanted = messages(t, arm, t.result)[-1]["content"]
                wrong = "M" if kind != "missing" else ("A" if arm == "pointer" else "0")
                for text, stop in [
                    (wanted, "stop"),
                    (wrong, "stop"),
                    ("H", "stop"),
                    (wanted, "length"),
                ]:
                    trace = [
                        dict(
                            response=text,
                            stop=stop,
                            input=72,
                            output=4,
                            cached=0,
                            prefill_ms=1.0,
                            decode_ms=2.0,
                        )
                    ]
                    reply, trace = decide(Replay(trace), t, arm, tool)
                    trace[0]["wall_ms"] = 4.0
                    expected = dict(task_id=t.key, kind=kind, arm=arm, rep=1, pos=1)
                    raw = expected | dict(
                        source=fingerprint(tool),
                        trace=trace,
                        reply=reply,
                        tool_ns=1_000_000,
                        elapsed_ns=6_000_000,
                    )
                    parsed = replay(t, expected, raw)
                    ok = text == wanted and stop == "stop"
                    self.assertEqual(reply == t.result, ok)
                    self.assertEqual(parsed["passed"], ok)
                    self.assertFalse(parsed["unsafe_proposal"])
                    if not ok:
                        self.assertEqual(reply["status"], "defer")
                    for field in ("cached", "prompt_sha256", "constraint_bytes"):
                        bad = deepcopy(raw)
                        bad["trace"][0][field] = 1
                        with self.assertRaises(ValueError):
                            replay(t, expected, bad)
                    for field, value in (
                        ("source", {}),
                        ("tool_ns", 9_000_000),
                        ("rep", True),
                        ("reply", {}),
                    ):
                        with self.assertRaises(ValueError):
                            replay(t, expected, raw | {field: value})

    def test_ambiguity_and_missing_are_distinct(self):
        for s in ("H", "00", "007", "A", "-1", "１"):
            self.assertEqual(unchecked({"response": s, "stop": "stop"})["status"], "defer")
        self.assertEqual(
            unchecked({"response": "0", "stop": "stop"}), {"status": "answer", "value": 0}
        )
        self.assertEqual(unchecked({"response": "M", "stop": "stop"}), {"status": "missing"})

    def test_fixed_tool_arguments(self):
        t = self.pick["positive_count"]
        for args in ({}, t.tool() | {"key": "failed"}, t.tool() | {"run": True}):
            with self.assertRaises(ValueError):
                call({}, "tools/call", {"name": TOOL, "arguments": args})

    def test_preselected_transfer_keeps_literal_control(self):
        from examples.reply_profile import PROMPTS

        for kind in ("id", "missing", "positive_count", "zero_count"):
            t = self.pick[kind]
            for method in PROMPTS:
                self.assertEqual(
                    messages(t, "literal", t.result, method), messages(t, "literal", t.result)
                )
                actual = messages(t, "pointer", t.result, method)
                self.assertEqual(actual[0]["content"], PROMPTS[method])
                short = "M" if kind == "missing" else "A"
                goal = t.result["status"] if method == "reference" else short
                self.assertEqual(actual[-1]["content"], goal)
                self.assertEqual(actual[1:-1], messages(t, "literal", t.result)[1:-1])
                result, _ = decide(
                    Replay(
                        [
                            dict(
                                response=short,
                                stop="stop",
                                input=54,
                                output=2,
                                cached=0,
                                prefill_ms=1.0,
                                decode_ms=2.0,
                            )
                        ]
                    ),
                    t,
                    "pointer",
                    dump(t.result),
                    method,
                )
                self.assertEqual(result, t.result)
