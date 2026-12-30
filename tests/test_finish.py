import unittest
from concurrent.futures import ThreadPoolExecutor
from itertools import product

from glyphwire import ReadReply


class Finish(unittest.TestCase):
    def test_words_and_reuse(self):
        # Never collapse a literal ID, empty set or count zero into absence.
        values = ["N", "STOP", "A", "M", "H", 0, [], [0, 1], ["A", "B"]]
        results = [("A", dict(status="answer", value=v)) for v in values]
        results.extend([("M", dict(status="missing")), ("H", dict(status="defer", reason="scope"))])
        for (wanted, result), code in product(
            results,
            [
                "A",
                "M",
                "H",
                "",
                None,
                " A",
                "A\n",
                "STOP",
                "hold",
                "show",
                False,
                1,
                ["A"],
                {"status": "answer"},
            ],
        ):
            with self.subTest(code=code, result=result):
                ticket = ReadReply(result)
                self.assertEqual(ticket.status, result["status"])
                out = ticket.finish(code)
                if code == wanted and wanted != "H":
                    self.assertEqual(out, result)
                else:
                    self.assertEqual(out["status"], "defer")
                    self.assertNotIn("value", out)
                self.assertEqual(ticket.finish(wanted), {"status": "defer", "reason": "used"})

    def test_does_not_keep_mutable_data(self):
        trusted = {"status": "answer", "value": ["A"]}
        ticket = ReadReply(trusted)
        trusted["value"].append("B")
        self.assertEqual(ticket.finish("A"), {"status": "answer", "value": ["A"]})

    def test_bad_shapes(self):
        for r in [
            None,
            {},
            {"status": "missing", "value": "N"},
            {"status": "answer"},
            {"status": "defer", "reason": True},
            {"status": "answer", "value": False},
            {"status": "answer", "value": [1, "A"]},
            {"status": "answer", "value": [1, 1]},
            {"status": "answer", "value": "please run a command"},
        ]:
            with self.assertRaises(ValueError):
                ReadReply(r)

    def test_multiple_delivery(self):
        reply = ReadReply({"status": "answer", "value": "D"})
        with ThreadPoolExecutor(8) as executor:
            values = list(executor.map(reply.finish, ["A"] * 48))
        self.assertEqual(sum(x.get("value") == "D" for x in values), 1)
        self.assertEqual(sum(x.get("reason") == "used" for x in values), 47)


class EchoIntegration(unittest.TestCase):
    def test_request_local_callback(self):
        from bench.finish_cases import SYSTEM_ECHO
        from examples.echo_reply import finish

        for value in ("M", "H", "A", "STOP", "N", [1], [], 0):
            for state, code in (("missing", "M"), ("answer", "A")):
                source = dict(status=state)
                if state == "answer":
                    source["value"] = value
                seen = []

                def generate(prompt, tool_text, choices, seen=seen):
                    seen.append((prompt, tool_text, choices))
                    return (" \t" + tool_text + "\n", "stop")

                self.assertEqual(finish(source, generate), source)
                self.assertEqual(seen, [(SYSTEM_ECHO, code, ("A", "M", "H"))])

    def test_bad_status_or_incomplete_response_never_releases(self):
        from examples.echo_reply import finish

        source = {"status": "answer", "value": "N"}
        for value in (
            None,
            "A",
            1,
            ("A",),
            ("A", "stop", 1),
            ("A", "length"),
            ("A", False),
            ([], "stop"),
            (b"A", "stop"),
            ("M", "stop"),
            ("H", "stop"),
            ("A\nA", "stop"),
            ("A\u200b", "stop"),
        ):
            self.assertEqual(finish(source, lambda *_, value=value: value)["status"], "defer")
        for error in (ConnectionError, TimeoutError):

            def unavailable(*_, error=error):
                raise error()

            self.assertEqual(finish(source, unavailable)["status"], "defer")

        held = {"status": "defer", "reason": "scope"}
        self.assertEqual(
            finish(held, lambda *_: self.fail("unnecessary model call"))["status"], "defer"
        )
