import json
import random
import unittest

from glyphwire import compact, expand_compact, filter_request
from glyphwire._json import MAX_BYTES, dump, load
from glyphwire.factor import factor, pattern, unfactor, unpattern


class FactorTests(unittest.TestCase):
    def test_sparse_by_id_and_all_types(self):
        rows = [
            {
                "id": str(n),
                "job": "static analysis",
                "status": "failed" if n == 37 else "passed",
                "matrix": [True, 1, 1.0, -0.0, False, None, "1"][n % 7],
                "zero": 0 if n != 13 else False,
            }
            for n in range(80)
        ]
        result = compact(dump(rows), len, format="keyed")
        self.assertEqual(result.kind, "keyed")
        x = load(result.text)
        self.assertEqual(x["status"], {"default": "passed", "by_id": {"37": "failed"}})
        self.assertEqual(x["job"], "static analysis")
        self.assertEqual(expand_compact(result.text, result.kind), dump(rows))
        self.assertEqual(compact(result.text, len, format="keyed").text, result.text)

    def test_keyed_rejects_ambiguous_bindings(self):
        for data in [
            [{"id": "1"}, {"id": "1"}],
            [{"id": 7}, {"id": 8}],
            [{"id": ""}, {"id": "A"}],
            [{"id": "A", "x": "a"}, {"x": "b", "id": "B"}],
            [{"id": "A", "x": {}}, {"id": "B", "x": None}],
            [{"id": "A"}],
            [{"tag": "1"}, {"tag": "2"}],
        ]:
            with self.assertRaises(ValueError):
                factor(data, len)
            actual = compact(dump(data), len, format="keyed")
            self.assertNotEqual(actual.kind, "keyed")
            self.assertEqual(expand_compact(actual.text, actual.kind), dump(data))
        for bad in [
            {"id": "A", "a": 1},
            {"id": ["A", "B"], "a": {"default": True, "by_id": {"Z": False}}},
            {"id": ["A", "B"], "a": [True]},
            {"id": ["A", "B"], "a": [None, {}]},
            {"id": ["A", "B"], "a": {"default": 0, "by_id": 5}},
            {"id": ["A", "B"], "a": {"default": 0}},
            {"id": ["A", "B"], "a": {"default": [], "by_id": {}}},
            {"id": [str(n) for n in range(1000)], "x": "🐍" * 330},
            {"id": ["A"] * 4, "x": None},
        ]:
            with self.assertRaises(ValueError):
                expand_compact(dump(bad), "keyed")

    def test_structured_log_template(self):
        raw = "".join(
            f"2026-12-29T10:00:{i:02d}Z INFO app=ci id={i} build={'⚠️' if i == 2 else 'ok'}\r\n"
            for i in range(60)
        )
        actual = compact(raw, len, format="trace")
        self.assertEqual(actual.kind, "pattern")
        self.assertEqual(expand_compact(actual.text, actual.kind), raw)
        self.assertEqual(len(load(actual.text)["rows"]), 60)
        self.assertIn("id={}", load(actual.text)["line"])
        self.assertEqual(compact(raw, len, format="log").text, raw)
        self.assertEqual(compact("a\n" * 400, len, format="trace").kind, "runs")
        for raw in ["one", "a\nb c\n", "{} x\n{} y\n", "xyz\n" * 10]:
            with self.assertRaises(ValueError):
                pattern(raw)
        for p in [
            {"line": "{}", "rows": [["x"], ["y", "z"]]},
            {"line": "{}", "rows": [["x"], [3]]},
            {"line": "{a}", "rows": [[], []]},
            {"line": "{}" * 129, "rows": [[], []]},
            {"line": "x" * 301 + "{}", "rows": [[""]] * 4096},
            {"line": "{}", "rows": ["x", "y"]},
            {"line": 1, "rows": [["x"]]},
        ]:
            with self.assertRaises(ValueError):
                unpattern(p)
        self.assertEqual(
            unpattern({"line": "{name!r} {}\n", "rows": [["A"], ["B"]]}),
            "{name!r} A\n{name!r} B\n",
        )

    def test_randomized_scalar_fidelity(self):
        rng = random.Random(2488)
        values = [1, 1.0, -0.0, True, False, 0, None, "", "⚠️", "page|1", 'ID="B"\n', "{}", "K"]
        for _ in range(100):
            rows = [
                {"id": f"k{i}", "x": rng.choice(values), "other": 0 if i % 17 else None}
                for i in range(rng.randint(2, 100))
            ]
            self.assertEqual(unfactor(load(factor(rows, len))), dump(rows))
            raw = "".join(f"test {i} label={row['x']}\n" for i, row in enumerate(rows))
            actual = compact(raw, len, format="trace")
            self.assertEqual(expand_compact(actual.text, actual.kind), raw)
            self.assertLessEqual(actual.after, actual.before)

    def test_same_eligibility_rules(self):
        raw = dump([{"id": str(n), "a_very_long_key": "abcde"} for n in range(100)])
        for lab in ("keyed", "trace", "lines", "rows"):
            with self.assertRaises(ValueError):
                filter_request(b"{}", tools={"a"}, count=len, format=lab)
        for kind in ("guarded", "labels"):
            content = (
                raw if kind == "guarded" else "".join(f"hello agent n={n}\n" for n in range(90))
            )
            messages = [dict(role=r, name="a", content=content) for r in ("user", "system", "tool")]
            envelope = dump({"messages": messages}).encode()
            actual = filter_request(envelope, tools={"a"}, count=len, format=kind)
            self.assertEqual(json.loads(actual.body)["messages"][:-1], messages[:-1])
            self.assertEqual(actual.changed, 1)
            self.assertEqual(compact(content, len, format=kind, minimum=MAX_BYTES).text, content)
