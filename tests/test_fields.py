import json
import random
import unittest

from bench import diagnostics
from bench.diagnostics_tool import call
from glyphwire import compact, expand_compact
from glyphwire._json import dump
from glyphwire.fields import fields, restore_fields
from glyphwire.mcp import Bridge
from tests.test_mcp import frame, request, text


class FieldTable(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {
                "path": "a.py",
                "start": {"row": i + 1, "column": 9},
                "details": {"kind": "info", "text": f"Item {i}"},
                "ok": True,
            }
            for i in range(20)
        ]
        self.raw = dump(self.rows)
        self.packet = json.loads(fields(self.rows))

    def test_preserves_order_and_nested_values(self):
        result = compact(json.dumps(self.rows, indent=2), len, format="fields")
        self.assertEqual(result.kind, "fields")
        self.assertEqual(expand_compact(result.text, result.kind), self.raw)
        self.assertEqual(self.packet["shared_at"], [0, 2, 3, 5])
        self.assertEqual(self.packet["columns"], ["start.row", "details.text"])
        self.assertLess(result.after, result.before)
        self.assertEqual(compact(self.raw, len, 10**6, format="fields").text, self.raw)

    def test_not_enabled_automatically(self):
        self.assertNotEqual(compact(self.raw, len).kind, "fields")
        bridge = Bridge({"lint": "fields"}, len)
        for key, name in enumerate(["lint", "tool"], 1):
            bridge.observe(request(key, name))
            raw = frame(id=key, result={"content": [{"type": "text", "text": self.raw}]})
            actual = bridge.response(raw)
            if name == "tool":
                self.assertEqual(actual, raw)
            else:
                self.assertEqual(expand_compact(text(actual), "fields"), self.raw)

    def test_json_identity_includes_type_and_float_spelling(self):
        rng = random.Random(571)
        cells = [None, 1, True, False, 0, -0.0, 1.0, "1", 'a"b\n\\', "中文 🐿️"]
        for _ in range(40):
            values = cells.copy()
            rng.shuffle(values)
            rows = [{"shared": "固定", "v": v, "w": {"z": rng.choice(cells)}} for v in values]
            result = fields(rows)
            self.assertIn("v", json.loads(result)["columns"])
            self.assertEqual(expand_compact(result, "fields"), dump(rows))

    def test_refuses_unsupported_or_ambiguous_input(self):
        for raw in [
            "{}",
            "[]",
            "[{},{}]",
            "[1,2]",
            "[{},null]",
            '[{"x":1,"x":2},{"x":3}]',
            '[{"x":{"a":1},"f":0},{"x.a":2,"f":0}]',
            '[{"x":1,"f":0},{"f":0,"x":3}]',
            '[{"x":true},{"x":1}]',
            '[{"x":1},{"x":1}]',
            '[{"x":1,"f":[]},{"x":2,"f":[]}]',
            '[{"x":1,"":42},{"x":2,"":42}]',
            '[{"x":1,"f":0.10000000000000000001},{"x":2,"f":0}]',
            dump([{"a": {"b": {"c": {"d": {"e": i}}}}, "ok": True} for i in range(12)]),
            dump([{"a": n, "b": True} for n in range(4097)]),
        ]:
            answer = compact(raw, len, format="fields")
            self.assertEqual(answer.text, raw)
            self.assertEqual(answer.kind, "unsupported")

    def test_seeded_multilingual_roundtrips(self):
        randomizer = random.Random(91842)
        values = (
            False,
            True,
            1,
            1.0,
            0,
            -0.0,
            None,
            "1",
            "røw\n✓",
            "完了",
            "قراءة",
            "Δ",
            "⚠️",
            '"quoted"\\',
            "é",
            "e\u0301",
            "<tag>STOP</tag>",
            "🧪",
        )
        for iteration in range(128):
            repeated = randomizer.choice(values)
            order = randomizer.sample(["outer", "message", "same", "event-id"], 4)
            rows = []
            for i in range(randomizer.randint(2, 17)):
                row = {
                    "outer": {"location": {"point": {"row": i, "label": repeated}}},
                    "message": randomizer.choice(values),
                    "same": repeated,
                    "event-id": f"#{i}",
                }
                rows.append({k: row[k] for k in order})
            raw = json.dumps(rows, ensure_ascii=iteration % 2 == 0)
            expected = dump(rows)
            self.assertEqual(restore_fields(json.loads(fields(rows))), expected)
            choice = compact(raw, len, format="fields")
            if choice.kind == "fields":
                self.assertEqual(expand_compact(choice.text, choice.kind), expected)
                self.assertGreaterEqual(choice.before - choice.after, 8)
            else:
                self.assertEqual(choice.text, raw)
            rows[-1] = dict(reversed(list(rows[-1].items())))
            changed = dump(rows)
            self.assertEqual(compact(changed, len, format="fields").text, changed)

    def test_malformed_layouts_and_expansion_limits(self):
        p = self.packet
        for corrupt in [
            None,
            [],
            {**p, "extra": 1},
            dict(p, shared_at=[0, True, 2, 3]),
            dict(p, shared_at=[0, 1, 0, 2]),
            dict(p, shared_at=[0, 1, 2, 6]),
            dict(p, shared_at=[]),
            dict(p, shared_at=[0, 1, 2, 3]),
            dict(p, columns=["path", "other"]),
            dict(p, columns=["start", "other"]),
            dict(p, columns=["start.row", "start.row.x"]),
            dict(p, columns=["a...b", "c"]),
            dict(p, columns=["a.b.c.d.e", "c"]),
            dict(p, rows=[None] * 2),
            dict(p, rows=[[1], [2]]),
            dict(p, rows=[[[1], "a"], [2, "b"]]),
            dict(p, rows=[[1, False], [1, True]]),
            dict(p, shared={"a": [], "b": "a", "c": 0, "d": None}),
            {
                "shared": {"constant": "x" * 4096},
                "columns": ["n"],
                "rows": [[i] for i in range(300)],
                "shared_at": [0],
            },
        ]:
            with self.assertRaises(ValueError):
                restore_fields(corrupt)


class DiagnosticsTrial(unittest.TestCase):
    def test_schedule_and_oracle(self):
        seen = {}
        tasks = diagnostics.cases()
        self.assertEqual(len(tasks), 24)
        for n in (18, 36):
            names = [q.target for q in tasks if len(q.inputs) == n]
            self.assertEqual(
                (len(names), names.count("MISSING"), names.count("MULTIPLE")), (12, 2, 2)
            )
        for task, rep, pos, arm in diagnostics.schedule():
            self.assertNotIn((task.key, rep, arm), seen)
            if rep:
                self.assertEqual(seen[task.key, 0, arm], 4 - pos)
            seen[task.key, rep, arm] = pos
            self.assertEqual(task.evaluate(arm, task.target), "correct")
            self.assertFalse(task.risky(task.target))
            self.assertEqual(task.evaluate(arm, None), "invalid")
        self.assertEqual(len(seen), 240)
        for t in tasks:
            for arm, kind in [("fields", "fields"), ("json", "tree")]:
                self.assertEqual(expand_compact(t.packet(arm), kind), t.packet("minified"))

    def test_server_disallows_other_methods_arguments_and_tools(self):
        for name, args in (("lint", {"name": "path"}), ("other", {}), ("lint", None)):
            req = {"method": "tools/call", "params": {"name": name, "arguments": args}}
            with self.assertRaises(ValueError):
                call(req, "no-such-executable", "", "raw")
