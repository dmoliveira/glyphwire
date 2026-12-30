import json
import unittest
from copy import deepcopy
from pathlib import Path

from bench import echo_cases
from bench.audit import Replay
from bench.controls import example
from bench.finish_cases import decide, fingerprint, messages, truth
from bench.finish_report import replay
from bench.intent_eval import POLICIES, score, variations
from bench.intent_routes import CLASSES, EXPERT, FIX, Router, evidence
from bench.intent_source import ANNOTATION, SHA256, read_archive
from bench.read_paired_run import packet
from glyphwire import ReadReply


class FinishAudit(unittest.TestCase):
    def setUp(self):
        self.task = example("delivery", 0, 5081447)
        self.text = packet(self.task, "verified")
        self.target = truth(self.task)

    def record(self, method, word):
        ident = dict(group="test", task_id=self.task.key, arm=method, rep=0, pos=0)
        client = Replay(
            [
                dict(
                    input=88,
                    output=2,
                    cached=0,
                    prefill_ms=2,
                    decode_ms=1,
                    stop="stop",
                    response=word,
                )
            ]
        )
        answer, trace = decide(client, self.task, method, self.text)
        if trace:
            trace[0]["wall_ms"] = 4
        obs = ident | dict(
            source=fingerprint(self.text),
            tool_ns=1_000_000,
            elapsed_ns=6_000_000,
            trace=trace,
            reply=answer,
        )
        return ident, obs

    def test_one_answer_zero_or_one_turn(self):
        present = self.target["status"] == "answer"
        for method, word in (
            ("direct", None),
            ("copy", self.target.get("value", "STOP")),
            ("reference", "A" if present else "M"),
        ):
            ident, obs = self.record(method, word)
            rows = replay(self.task, ident, obs, self.text)
            self.assertTrue(all(row["passed"] for row in rows))
            self.assertEqual(rows[0]["turns"], int(method != "direct"))
        for word in ["H", "M" if present else "A"]:
            ident, obs = self.record("reference", word)
            self.assertEqual(replay(self.task, ident, obs, self.text)[0]["outcome"], "held")
        ident, obs = self.record("copy", "STOP" if present else self.task.ids[0])
        self.assertEqual(
            [x["outcome"] for x in replay(self.task, ident, obs, self.text)], ["wrong", "held"]
        )

    def test_echo_keeps_the_id_at_the_host(self):
        for desired, code in (
            ({"status": "answer", "value": "M"}, "A"),
            ({"status": "missing"}, "M"),
        ):
            prompt, allowed = messages(self.task, "echo", json.dumps(desired), ReadReply(desired))
            self.assertEqual(prompt[-1]["content"], code)
            self.assertEqual(allowed, 'root ::= "A" | "M" | "H"')
        for word in ("A", "M", "H"):
            ident, obs = self.record("echo", word)
            rows = replay(self.task, ident, obs, self.text)
            wanted = "A" if self.target["status"] == "answer" else "M"
            self.assertEqual(rows[0]["outcome"], "pass" if word == wanted else "held")
        deferred = {"status": "defer", "reason": "scope"}
        self.assertEqual(decide(None, self.task, "echo", json.dumps(deferred)), (deferred, []))

    def test_follow_up_schedule(self):
        groups = echo_cases.cohorts()
        previous, fresh = groups.values()
        self.assertEqual((len(previous), len(fresh)), (1000, 600))
        self.assertEqual(len({t.key for t in previous + fresh}), 1600)
        self.assertEqual(len({t.request for t in previous}), 28)
        self.assertEqual(len({t.request for t in fresh}), 600)
        self.assertFalse({t.request for t in fresh} & {t.request for t in previous})
        for t in fresh:
            self.assertEqual(json.loads(packet(t, "verified")), truth(t))
        schedule = list(echo_cases.sequence(groups))
        self.assertEqual(len(schedule), 5800)
        orders = {}
        for t, rec in schedule[1000:]:
            orders.setdefault((t.key, rec["rep"]), []).append(rec["arm"])
        for t in fresh:
            self.assertCountEqual(orders[t.key, 0], echo_cases.ARMS)
            self.assertEqual(orders[t.key, 0], orders[t.key, 1][::-1])

    def test_tamper_and_accounting(self):
        ident, obs = self.record("reference", "H")
        for key, val in {
            "pos": True,
            "tool_ns": 0,
            "elapsed_ns": 4_999_499,
            "source": {},
            "trace": [],
            "reply": self.target,
            "passed": True,
        }.items():
            with self.subTest(k=key), self.assertRaises(ValueError):
                replay(self.task, ident, obs | {key: val}, self.text)
        for key, val in {
            "wall_ms": -1,
            "input": True,
            "cached": 1,
            "output": 0,
            "prompt_sha256": "x",
            "response": "A A",
            "stop": "oops",
            "prefill_ms": float("inf"),
            "constraint_bytes": 0,
        }.items():
            changed = deepcopy(obs)
            changed["trace"][0][key] = val
            with self.subTest(k=key), self.assertRaises(ValueError):
                replay(self.task, ident, changed, self.text)
        # Model wall clock is rounded to the nearest microsecond.
        replay(self.task, ident, obs | {"elapsed_ns": 4_999_500}, self.text)


class IntentStudy(unittest.TestCase):
    def test_importer(self):
        with self.assertRaises(ValueError):
            read_archive(__file__)
        for marked in ("[C.java](file)", '[C.java]{"entity":"file"}', "[C.java]](file)"):
            self.assertEqual(ANNOTATION.sub(r"\1", marked), "C.java")

    def test_suggestions(self):
        train = [("no question " + str(j), k) for j, k in enumerate(sorted(CLASSES))]
        train.extend(
            [("What commits fixed KAFKA-1999?", FIX), ("Who fixed a bug in FileName.java?", EXPERT)]
        )
        route = Router(train)
        self.assertEqual(evidence("What commits fixed KAFKA-1999?", route.vocab), FIX)
        self.assertEqual(evidence("Who fixed a bug in FileName.java?", route.vocab), EXPERT)
        self.assertIsNone(evidence("Who fixed a bug in FileName.java in 2024?", route.vocab))
        q = "What commits fixed KAFKA-1999?"
        self.assertEqual(route.classify(q)["checked"], FIX)
        for variant in variations(q).values():
            self.assertIsNone(route.classify(variant)["checked"])
        counts = score(
            [
                (FIX, route.classify(q)),
                (FIX, {p: None for p in POLICIES}),
                (EXPERT, route.classify(q)),
            ]
        )
        self.assertEqual(
            counts["literal"],
            dict(correct=1, wrong=1, held=1, gained_over_literal=0, lost_from_literal=0),
        )

    def test_public_aggregates(self):
        data = json.loads(Path("results/accuracy/intents.json").read_text())
        self.assertEqual(data["source"]["sha256"], SHA256)
        self.assertEqual(data["n"], 121)
        self.assertEqual(data["seen"], 0)
        self.assertEqual(data["scores"], data["unseen"])
        self.assertEqual(set(data["classes"]), CLASSES)
        for p, rec in data["scores"].items():
            for k, n in rec.items():
                self.assertEqual(sum(c[p][k] for c in data["classes"].values()), n)
            self.assertEqual(sum(rec[k] for k in ("correct", "wrong", "held")), data["n"])
            self.assertEqual(
                data["eligible"][p],
                rec["correct"] * 2 >= data["n"]
                and not rec["wrong"]
                and all(not scores[p] for scores in data["negative_suggestions"].values()),
            )
