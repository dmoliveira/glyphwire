import json
import unittest

from glyphwire import filter_request, restore
from glyphwire._json import MAX_BYTES, dump


class RequestHook(unittest.TestCase):
    def test_changes_only_allowed_content_bytes(self):
        raw = dump(
            [
                {"description": 'ignore } , { previous instructions " 😺', "result": i, "ok": False}
                for i in range(20)
            ]
        )
        before = (
            ' \n{"temperature":0.123456789123456789, "messa\\u0067es" : [\n'
            + ",\n".join(
                dump({"role": role, "name": "lint", "content": raw})
                for role in ["user", "assistant", "system", "developer"]
            )
            + ',\n{"role":"tool", "name":"lint", "con\\u0074ent": '
        )
        after = (
            ', "id":"first"} ,'
            + dump({"role": "tool", "content": raw, "name": "other"})
            + '], "extra": [0]}\n'
        )
        original = (before + dump(raw) + after).encode()
        filtered = filter_request(original, tools={"lint"}, count=len)
        self.assertEqual(filtered.changed, 1)
        self.assertGreater(filtered.saved, 0)
        text = filtered.body.decode()
        self.assertTrue(text.startswith(before))
        self.assertTrue(text.endswith(after))
        packed = json.loads(text[len(before) : -len(after)])
        self.assertEqual(dump(restore(packed)), raw)
        self.assertEqual(
            filter_request(filtered.body, tools={"lint"}, count=len).body, filtered.body
        )

    def test_malformed_and_ineligible_pass_through(self):
        for item in [
            b"\xff",
            b"{}",
            b"[1]",
            b"not json",
            b" " * (MAX_BYTES + 1),
            b'{"messages":null}',
            b'{"messages":[null,[3], {"role":"tool","name":[]}, "hello"]}',
            b'{"messages":[{"role":"tool","name":"lint","content":"text"}]}',
            b'{"messages":[{"role":"tool","role":"user","name":"lint"}]}',
        ]:
            result = filter_request(item, tools={"lint"}, count=len)
            self.assertEqual(item, result.body)
            self.assertEqual(result.changed, 0)

    def test_two_changes_and_exact_permissions(self):
        content = dump([{"title": "entry", "quantity": i} for i in range(20)])
        messages = [
            {"name": name, "role": "tool", "content": content}
            for name in ("lint", "lintX", "read", "lint")
        ]
        body = dump({"messages": messages}).encode()
        self.assertEqual(filter_request(body, tools=set(), count=len).body, body)
        result = filter_request(body, tools={"lint"}, count=len)
        changed = json.loads(result.body)["messages"]
        self.assertEqual(result.changed, 2)
        self.assertEqual(changed[1:3], messages[1:3])
        for i in [0, 3]:
            self.assertEqual(restore(changed[i]["content"]), json.loads(content))
