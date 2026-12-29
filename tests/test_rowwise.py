import random
import unittest

from glyphwire import compact, expand_compact
from glyphwire._json import dump
from glyphwire.mcp import policies
from glyphwire.rowwise import line_table, restore_lines, restore_rows, row_choices


class Rowwise(unittest.TestCase):
    def test_constant_cells_preserve_order_and_type(self):
        rows = [
            dict(id=f"test{i}", kind="unit", ok=i != 13, tag="v3", attempts=2, active=True)
            for i in range(60)
        ]
        result = compact(dump(rows), len, format="rows")
        self.assertEqual(result.kind, "rows")
        self.assertIn("1:kind=unit", result.text)
        self.assertIn("4:attempts=2", result.text)
        self.assertIn("test13", result.text)
        self.assertEqual(expand_compact(result.text, "rows"), dump(rows))
        for proposal in row_choices(rows):
            self.assertEqual(restore_rows(proposal), dump(rows))
        for lab in ("keyed", "trace", "rows", "lines"):
            with self.assertRaises(ValueError):
                policies([f"checks={lab}"])

    def test_random_scalars(self):
        rng = random.Random(8013)
        pool = [
            "true",
            "null",
            "0.0",
            "01",
            "A|B",
            "with spaces",
            "a\tb",
            "x=2",
            "node:3",
            "",
            "10e3",
            "'quoted'",
            'a"b',
            "x\ny",
            "Ω",
            "\u2028",
            1,
            1.0,
            -0.0,
            None,
            True,
            False,
            "🐍",
        ]
        for _ in range(150):
            rows = [
                {"id": str(i), "same": "hello", "name": rng.choice(pool), "v": rng.choice(pool)}
                for i in range(rng.randint(2, 32))
            ]
            src = dump(rows)
            for text in row_choices(rows):
                self.assertEqual(restore_rows(text), src)
            actual = compact(src, len, format="rows")
            self.assertEqual(expand_compact(actual.text, actual.kind), src)

    def test_unsupported_and_invalid(self):
        for data in [
            [],
            [{"id": "B", "z": 0}] * 6,
            [{"id": "A", "d": {}}, {"id": "B", "d": {}}],
            [{"k": 10}, {"k": 20}],
            [{"id": "A", "x y": 1}, {"id": "B", "x y": 2}],
        ]:
            self.assertEqual(compact(dump(data), len, format="rows").text, dump(data))
        for text in [
            "@2\nid a\nA 1\nA 2",
            "@2\nid a\nA 1\nB",
            "@2\nid a\nA []\nB 1",
            "@3\nid a\nA 1\nB 2",
            "@2\nid a\nA 1\nB 1e99",
            "@2 9:z=4\nid a\nA 1\nB 1",
            "@2 1:id=bad\nid a\nA 1\nB 1",
            "@2\nid a\n1 1\nB 2",
            "@1000 1:z=" + "a" * 1100 + "\nid\n" + "\n".join(f"x{i}" for i in range(1000)),
        ]:
            with self.assertRaises(ValueError, msg=text[:50]):
                expand_compact(text, "rows")

    def test_log_table_with_and_without_repeats(self):
        for n in (1, 4):
            raw = "".join(
                (f"10:22:{i:02d}Z INFO worker={i} step=deploy scope=web build=version12\n") * n
                for i in range(32)
            )
            actual = compact(raw, len, format="lines")
            self.assertEqual(actual.kind, "lines")
            self.assertEqual(expand_compact(actual.text, "lines"), raw)
            self.assertEqual(restore_lines(line_table(raw)), raw)
            self.assertIn("repeat" if n > 1 else "once", actual.text)
        for bad in [
            "@5 once *\nvalue",
            "@4 repeat *\n0 value",
            "@4 repeat *\n4 too many",
            "@4 repeat *\n5 value",
            "@4 repeat *\n1 x\n3 \t",
            "@4096 repeat " + "Q" * 264 + "*\n4096 x",
        ]:
            with self.assertRaises(ValueError):
                expand_compact(bad, "lines")
        for raw in ("aaa*\nbbb*\n", "abc\ndef", "A\r\nB\r\n", "a b\nc\n"):
            self.assertEqual(compact(raw, len, format="lines").text, raw)

    def test_guarded_records(self):
        rows = [
            dict(id=f"item{i}", service=f"node{i}", workers=i, team="fabrikam") for i in range(16)
        ]
        raw = dump(rows)
        compacted = compact(raw, len, format="guarded")
        self.assertEqual(compacted.kind, "rows")
        self.assertEqual(expand_compact(compacted.text, compacted.kind), raw)
        for source in [
            [{**r, "status": 409} for r in rows],
            [{**r, "status": "429"} for r in rows],
            [{**r, "team": r["service"]} for r in rows],
        ]:
            raw = dump(source)
            self.assertEqual(compact(raw, len, format="guarded").text, raw)
            self.assertNotEqual(compact(raw, len, format="rows").text, raw)
