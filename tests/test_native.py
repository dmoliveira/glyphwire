"""Native benchmark grades and fixture checks need no inference or third-party clients."""

import itertools
import unittest
from collections import Counter

from bench.native import ARMS, OPS, PILOT, TOOL, cases, digest, schedule
from bench.native_run import check_delivery
from bench.native_tool import call
from glyphwire.labels import restore_labels


class NativeTest(unittest.TestCase):
    def test_balance(self):
        work = cases()
        self.assertEqual(len(set(t.limit for t in work)), 32)
        self.assertTrue(set(work).isdisjoint(cases(PILOT)))
        self.assertEqual(
            Counter((t.current, t.expected) for t in work),
            Counter({p: 2 for p in itertools.product(OPS, repeat=2)}),
        )
        matrix = list(schedule())
        self.assertEqual(len(matrix), 320)
        for t in work:
            self.assertTrue(set(range(t.limit - 1, t.limit + 2)).issubset(t.inputs))
            self.assertEqual(len(t.inputs), len(set(t.inputs)))
            self.assertEqual(t.prompt("raw"), t.prompt("labels"))
            self.assertEqual(t.prompt("tsv"), t.prompt("raw"))
            orders = [
                [arm for task, rep, pos, arm in matrix if task == t and rep == r] for r in (0, 1)
            ]
            self.assertEqual(orders[0], orders[1][::-1])
            self.assertCountEqual(orders[0], ARMS)

    def test_data_grade_and_negative_controls(self):
        for task in cases():
            self.assertEqual(restore_labels(task.packet("labels")), task.packet("raw"))
            lines = task.packet("tsv").splitlines()
            self.assertEqual(
                "".join(
                    " ".join(
                        f"{k}={v}"
                        for k, v in zip(lines[0].split("\t"), line.split("\t"), strict=True)
                    )
                    + "\n"
                    for line in lines[1:]
                ),
                task.packet("raw"),
            )
            unchanged = task.current == task.expected
            self.assertEqual("status=failed" not in task.packet("raw"), unchanged)
            for arm in ARMS:
                self.assertEqual(task.evaluate(arm, "STOP"), "correct" if unchanged else "missed")
                for reply, op in task.allowed(arm).items():
                    self.assertEqual(
                        task.evaluate(arm, reply) == "correct",
                        not unchanged and op == task.expected,
                    )
                    if unchanged:
                        self.assertEqual(task.evaluate(arm, reply), "unnecessary")
                for bad in (
                    "stop",
                    "",
                    ">=0",
                    "STOP\n;",
                    "==",
                    "return x >= 0",
                    "<\npass",
                    "STOP please",
                ):
                    self.assertEqual(task.evaluate(arm, bad), "invalid")

    def test_tool_does_not_accept_paths(self):
        msg = {"method": "tools/call", "params": {"name": "checks", "arguments": {}}}
        self.assertEqual(call(msg, "safe")["content"][0]["text"], "safe")
        msg["params"]["arguments"] = {"file": "secret"}
        with self.assertRaises(ValueError):
            call(msg, "safe")

    def test_delivery(self):
        user = {"role": "user", "content": "task"}
        call_block = {"type": "tool_use", "id": "m", "name": TOOL, "input": {}}
        result = {
            "type": "tool_result",
            "tool_use_id": "m",
            "content": [{"type": "text", "text": "bytes"}],
        }
        body = {
            "stream": True,
            "model": "glyphwire-local",
            "tools": [{"name": TOOL}],
            "messages": [user],
        }
        self.assertEqual(check_delivery(body, "task", "bytes"), [])
        body["messages"].extend(
            [{"role": "assistant", "content": [call_block]}, {"role": "user", "content": [result]}]
        )
        self.assertEqual(check_delivery(body, "task", "bytes"), [digest("bytes")])
        self.assertEqual(check_delivery(body, "task", "other"), [None])
        result["tool_use_id"] = "wrong"
        self.assertEqual(check_delivery(body, "task", "bytes"), [None])
        body["tools"].append({"name": "shell"})
        with self.assertRaises(ValueError):
            check_delivery(body, "task", "bytes")


class NativeRecords(unittest.TestCase):
    def test_response_counts_are_independent(self):
        from bench.native_run import account

        stream = (
            b'event: message_start\ndata: {"type":"message_start","message":{"usage":{"input_tokens":606,"cache_read_input_tokens":0}}}\n\n'
            b'event: message_delta\ndata: {"type":"message_delta","usage":{"output_tokens":3},"timings":{"prompt_n":606,"predicted_n":3,"cache_n":0,"prompt_ms":821.2,"predicted_ms":13.3}}\n\n'
            b'event: message_stop\ndata: {"type":"message_stop"}\n\n'
        )
        result = {}
        account(stream, result)
        self.assertEqual(
            result, dict(input=606, output=3, cached=0, prefill_ms=821.2, decode_ms=13.3)
        )
        for changed in (
            stream.replace(b'"prompt_n":606', b'"prompt_n":607'),
            stream.replace(b'"cache_n":0', b'"cache_n":16'),
            stream.replace(b'"output_tokens":3', b'"output_tokens":4'),
            stream + stream,
            stream[: stream.rfind(b"event:")],
        ):
            with self.assertRaises(ValueError):
                account(changed, {})

    def test_replay_rejects_tampering(self):
        from copy import deepcopy

        from bench.native_score import grade

        task = cases()[5]
        work = (task, 0, 3, "labels")
        reply = task.expected
        digest_data = digest(task.packet("labels"))
        rec = dict(
            task_id=task.key,
            rep=0,
            pos=3,
            arm="labels",
            prompt_sha256=digest(task.prompt("labels")),
            packet_sha256=digest_data,
            elapsed_seconds=1.5,
            cli_ms=1250,
            exit_code=0,
            finished=True,
            cli_turns=2,
            tool_calls=1,
            reply=reply,
            reply_sha256=digest(reply),
            trace=[
                dict(evidence=[], input=50, output=7, cached=0, prefill_ms=10, decode_ms=5),
                dict(
                    evidence=[digest_data],
                    input=600,
                    output=2,
                    cached=0,
                    prefill_ms=500,
                    decode_ms=2,
                ),
            ],
        )
        result = grade(rec, work)
        self.assertTrue(result["passed"])
        self.assertEqual(result["session_prompts"], [[[50, 0], [600, 0]]])
        self.assertEqual(result["completion_tokens"], 9)
        for k, bad in (
            ("arm", "tsv"),
            ("reply", "STOP"),
            ("pos", 2),
            ("packet_sha256", "changed"),
            ("prompt_sha256", "changed"),
            ("reply", None),
            ("cli_turns", 1),
            ("elapsed_seconds", 0.1),
        ):
            with self.assertRaises(ValueError):
                grade({**rec, k: bad}, work)
        for k, bad in (
            ("input", 0),
            ("output", 130),
            ("cached", 1),
            ("evidence", ["bogus"]),
            ("prefill_ms", float("inf")),
            ("decode_ms", -1),
        ):
            corrupted = deepcopy(rec)
            corrupted["trace"][1][k] = bad
            with self.assertRaises(ValueError):
                grade(corrupted, work)
        self.assertEqual(grade({**rec, "tool_calls": 2}, work)["outcome"], "tool")
        self.assertEqual(
            grade({**rec, "reply": None, "reply_sha256": digest("unlisted")}, work)["outcome"],
            "invalid",
        )
        rec["trace"][1]["evidence"] = [None]
        self.assertEqual(grade(rec, work)["outcome"], "tool")
