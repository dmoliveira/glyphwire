import json
import subprocess
import sys
import unittest

from bench import controls, host
from glyphwire import checked_table, expand_compact, lookup
from glyphwire._json import dump
from glyphwire.mcp import Bridge, policies

ROWS = [
    dict(
        id=chr(65 + i),
        part=f"file{i}",
        test_state="fail" if i == 7 else "ok",
        code=409 + i,
        team="kiosk",
    )
    for i in range(16)
]


class TypedLookup(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(lookup(ROWS, {"code": 416}), "H")
        self.assertEqual(lookup(ROWS, {"test_state": "fail"}), "H")
        self.assertIsNone(lookup(ROWS, {"code": 429}))
        self.assertIsNone(lookup([], {"code": 429}))
        self.assertRaises(ValueError, lookup, [*ROWS, ROWS[0]], {"code": 416})
        for condition in (
            {"code": "416"},
            {"code": True},
            {"code": 1.1},
            {"code": None},
            {"id": 7},
            {"team": "kiosk"},
            {"test_state": "ok"},
            {"code": 416, "part": "file7"},
            {},
            [],
            {"other": 0},
        ):
            with self.assertRaises(ValueError):
                lookup(ROWS, condition)
        self.assertRaises(ValueError, lookup, [{"id": "A", "flag": 1}], {"flag": True})

    def test_preserve_all_rows_and_skip_unsafe(self):
        raw = dump(ROWS)
        packed = checked_table(raw, {"code": 416}, len)
        self.assertLess(packed.after, packed.before)
        self.assertEqual(expand_compact(packed.text, packed.kind), raw)
        for guard in ({"code": 429}, {"team": "kiosk"}, {"part": 3}, None):
            self.assertEqual(checked_table(raw, guard, len).text, raw)

    def test_two_pending_queries_reverse_delivery(self):
        b = Bridge(policies(["find=lookup"]), len)
        for i, args in enumerate(
            [
                {"where": {"code": 416}},
                {"where": {"code": 429}},
                {},
                {"where": {"code": 416, "team": "kiosk"}},
            ]
        ):
            b.observe(
                dump(
                    {
                        "jsonrpc": "2.0",
                        "id": i,
                        "method": "tools/call",
                        "params": {"name": "find", "arguments": args},
                    }
                ).encode()
            )
        for i in reversed(range(4)):
            raw = dump(
                {
                    "jsonrpc": "2.0",
                    "id": i,
                    "result": {"content": [{"type": "text", "text": dump(ROWS)}]},
                }
            ).encode()
            result = b.response(raw)
            if i == 0:
                self.assertNotEqual(raw, result)
                self.assertEqual(
                    expand_compact(json.loads(result)["result"]["content"][0]["text"], "rows"),
                    dump(ROWS),
                )
            else:
                self.assertEqual(raw, result)
        for mode in ("rows", "guarded", "lines", "trace", "keyed"):
            self.assertRaises(ValueError, policies, ["find=" + mode])

    def test_commands(self):
        for where, want in [({"code": 416}, "H"), ({"code": 429}, None)]:
            response = subprocess.check_output(
                [sys.executable, "-m", "glyphwire", "lookup"],
                input=dump({"rows": ROWS, "where": where}),
                text=True,
            )
            self.assertEqual(json.loads(response), {"id": want})

    def test_predicate_available_to_all_conditions(self):
        t = host.cases(12, host.SEEDS["lookclient"], controls.FAMILIES["grids"], 0)
        self.assertEqual(len(t), 48)
        for case in t:
            condition = host.arguments(case, "lookclient")["where"]
            self.assertEqual(lookup(case.rows, condition), case.expected.ref)
            raw = controls.original(case)
            self.assertEqual(host.packet(case, "lookclient", "brief", len), raw)
            self.assertEqual(
                host.packet(case, "lookclient", "wire", len) == raw, case.expected.ref is None
            )
