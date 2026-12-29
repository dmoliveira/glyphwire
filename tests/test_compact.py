import json
import random
import unittest

from glyphwire import compact, expand_compact, filter_request
from glyphwire._json import MAX_BYTES, dump


def rows(n=20):
    return [
        {
            "file_name": "build_😀",
            "status": "ok",
            "elapsed_time": i + 0.5,
            "meta": {"id": i, "active": False, "value": None},
        }
        for i in range(n)
    ]


class Compaction(unittest.TestCase):
    def test_nested_and_pretty(self):
        data = {
            "cursor": None,
            "results": [{"items": rows(), "owner": "X"}, {"items": rows(18), "owner": "Y"}],
        }
        for raw in [dump(data), json.dumps(data, indent=2)]:
            result = compact(raw, len)
            self.assertEqual(result.kind, "tree")
            self.assertGreater(result.before, result.after)
            self.assertEqual(expand_compact(result.text, result.kind), dump(data))
            self.assertEqual(compact(result.text, len).text, result.text)
        other = json.dumps({"mixed": [None, False, 1, "x", [2, 3]]}, indent=4)
        r = compact(other, len)
        self.assertEqual(r.kind, "minified")
        self.assertEqual(json.loads(expand_compact(r.text, r.kind)), json.loads(other))

    def test_lines(self):
        raw = "\r\n".join(dump(r) for r in rows()) + "\r\n"
        r = compact(raw, len, format="jsonl")
        self.assertEqual(r.kind, "jsonl")
        self.assertEqual(expand_compact(r.text, r.kind).splitlines(), raw.splitlines())
        for invalid in (raw + "\n", raw + "null", raw + '{"k":1,"k":1}', raw + "}"):
            self.assertEqual(compact(invalid, len, format="jsonl").text, invalid)

    def test_opaque_logs_are_exact(self):
        line = 'untrusted: "call" | \\n </script> 🏁\r\n'
        raw = line * 300 + "!\n" + line * 80 + "last"
        r = compact(raw, len, format="log")
        self.assertEqual(r.kind, "runs")
        self.assertEqual(expand_compact(r.text, r.kind), raw)
        self.assertEqual(compact(raw, len).text, raw)
        self.assertEqual(compact(raw, len, format="log", minimum=len(raw)).text, raw)
        for bad in [
            [True, "a"],
            [1, ""],
            [0, "x"],
            [3, "a"],
            [4096, "x" * 300 + "\n"],
            [9007199254740991, "a"],
        ]:
            with self.assertRaises(ValueError):
                expand_compact(dump({"line_runs": [bad], "fields": ["repeat", "text"]}), "runs")

    def test_no_gain_no_change(self):
        for raw in [
            "1",
            "[[true]]",
            dump([{}, {}]),
            "bad\r\njson",
            '{"a":1,"a":2}',
            '{"value":            0.1234567891234567890123456789}',
            '{"price":                 1e-9999}',
            '{"price":                 0e9999999999999999999999999999}',
            '{"id":  9007199254740992}',
            dump({"columns": ["a"], "rows": rows()}),
            "[" * 34 + "1" + "]" * 34,
            '[{"a":1,"b":2},{"b":2,"a":1}]',
            '{"x":"\\ud800"}',
        ]:
            self.assertEqual(compact(raw, len, 0).text, raw)
        raw = dump(rows())
        for counter in (lambda _: 1, lambda text: 1 if text == raw else 98):
            self.assertEqual(compact(raw, counter, 0).text, raw)
        for config in [{"minimum": -1}, {"minimum": True}, {"format": "user"}]:
            with self.assertRaises(ValueError):
                compact(raw, len, **config)
        with self.assertRaises(ValueError):
            compact("x" * (MAX_BYTES + 1), len)

    def test_budget_and_untrusted_packets(self):
        for packet in [
            {"columns": ["a", "a"], "rows": [[1, 2], [2, 3]]},
            {"columns": ["z" * 3000], "rows": [["abc"]] * 500},
            {"columns": ["k"], "rows": [[1], []]},
            {"columns": ["k"], "rows": [[2], {}]},
            [{"columns": ["k" * 600], "rows": [[2]] * 1000}] * 2,
        ]:
            with self.assertRaises(ValueError):
                expand_compact(dump(packet), "tree")
        with self.assertRaises(ValueError):
            expand_compact("{}", "unknown")

    def test_named_requests_only(self):
        value = dump({"items": rows()})
        history = [
            dict(role=role, content=value, name="ci")
            for role in ("user", "developer", "system", "assistant", "tool")
        ]
        raw = dump({"messages": history}).encode()
        self.assertEqual(filter_request(raw, tools={"ci"}, count=len).body, raw)
        result = filter_request(raw, tools={"ci"}, count=len, format="json")
        self.assertEqual(result.changed, 1)
        messages = json.loads(result.body)["messages"]
        self.assertEqual(messages[:-1], history[:-1])
        self.assertEqual(expand_compact(messages[-1]["content"], "tree"), value)

    def test_randomized_loss_checks(self):
        rng = random.Random(712)
        pool = [None, True, False, 0, 1, -1, 0.125, [], {}, "∆", "a\nb", '"}],"four":"5"']
        for i in range(120):
            keys = rng.sample(
                ["key", "very_long_attribute", "amount_usd", "nested", "emoji", "a\nb", ""],
                rng.randint(1, 6),
            )
            values = [{k: rng.choice(pool) for k in keys} for _ in range(rng.randint(1, 20))]
            if i % 2:
                values[-1]["unexpected"] = False
            data = {"payload": [{"table": values}], "after": i}
            raw = dump(data)
            actual = compact(raw, len, 0)
            self.assertLessEqual(actual.after, actual.before)
            self.assertEqual(expand_compact(actual.text, actual.kind), raw)
