"""The post-study shortcut only handles already-known F821 names."""

import json
import unittest
from collections import Counter

from bench.diagnostics import cases
from examples.ruff_lookup import locate
from glyphwire import expand_compact


class RuffLookupTest(unittest.TestCase):
    def test_both_json_forms_against_source(self):
        coverage = Counter()
        for task in cases():
            coverage[task.target if not task.target.isdigit() else "unique"] += 1
            self.assertEqual(locate(task.packet("raw"), task.name), task.target)
            restored = expand_compact(task.packet("fields"), "fields")
            self.assertEqual(locate(restored, task.name), task.target)
        self.assertEqual(coverage, {"unique": 16, "MISSING": 4, "MULTIPLE": 4})

    def test_same_line_two_occurrences(self):
        rows = [
            {
                "code": "F821",
                "filename": "-",
                "message": "Undefined name `item`",
                "location": {"row": 3, "column": c},
            }
            for c in (5, 16)
        ]
        self.assertEqual(locate(json.dumps(rows), "item"), "MULTIPLE")
        self.assertEqual(locate(json.dumps(rows), "Item"), "MISSING")
        self.assertEqual(locate(json.dumps(rows), "ite"), "MISSING")
        self.assertEqual(locate("[]", "item"), "MISSING")

    def test_invalid_input_does_not_become_a_miss(self):
        task = cases()[0]
        first = json.loads(task.packet("raw"))[0]
        for item in [
            first,
            dict(first, filename="second.py"),
            dict(first, code="F401"),
            dict(first, message="changed"),
            dict(first, location={"row": True, "column": 3}),
            dict(first, location={"row": 1, "column": 0}),
        ]:
            with self.assertRaises(ValueError):
                locate(json.dumps([first, item]), task.name)
        for text in ('{"x":1,"x":2}', "null", "not JSON", "[false]"):
            with self.assertRaises(ValueError):
                locate(text, task.name)
        for name in ("", "a.b", "partial*", "item\n", "q" * 257, None):
            with self.assertRaises(ValueError):
                locate("[]", name)
