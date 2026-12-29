import unittest
from string import ascii_uppercase

from glyphwire import Action, Selection, bind, one_token_ids


class Vocabulary(unittest.TestCase):
    def test_intersection(self):
        def a(word):
            return 1 if word in {"RA", "RB", "RC"} else 2

        def b(word):
            return 1 if word in {"RB", "RD", "RC"} else 2

        ids = one_token_ids("read", a, b)
        self.assertEqual(ids, "BC")
        self.assertEqual(one_token_ids("test", a, b), "")
        mapping = bind(["cart.py", "events.py"], ids)
        self.assertEqual(mapping, {"B": "cart.py", "C": "events.py"})
        menu = Selection("read", mapping)
        self.assertEqual(menu.accept("RB"), Action("read", "B"))
        self.assertEqual(one_token_ids("choose", lambda x: 1), ascii_uppercase)

    def test_no_truncation_or_reassignment(self):
        for entries, ids in [
            ([], "A"),
            (["x", "y"], "A"),
            (["x", "x"], "AB"),
            (["x"], "AA"),
            (["x"], "a"),
            (["x"], ""),
            ("text", "ABCD"),
        ]:
            with self.assertRaises(ValueError):
                bind(entries, ids)
        with self.assertRaises(ValueError):
            one_token_ids("read")
        with self.assertRaises(ValueError):
            one_token_ids("hold", len)


class Navigation(unittest.TestCase):
    def test_frozen_files_and_symbols(self):
        import ast
        from pathlib import Path

        from bench.navigation import MANIFEST

        for name, symbols, _ in MANIFEST:
            root = ast.parse(Path(name).read_text())
            actual = {
                n.name for n in ast.walk(root) if isinstance(n, (ast.FunctionDef, ast.ClassDef))
            }
            actual.update(
                n.id
                for n in ast.walk(root)
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)
            )
            self.assertLessEqual(set(symbols.split()), actual, name)

    def test_resolved_identity(self):
        from bench.languages import render
        from bench.navigation import ARMS, READ_IDS, cases
        from bench.selection import Router, bare
        from glyphwire import encode
        from tests.test_bench import Fake

        data = cases(24, 3267, ["navigate", "unlisted"], 0)
        self.assertEqual(len(data), 28)
        changed = 0
        for t in data:
            for arm in ARMS:
                expected = t.expected
                if arm == "wire" and expected.ref:
                    ref = READ_IDS[t.ids.index(expected.ref)]
                    changed += ref != expected.ref
                    expected = Action("read", ref)
                text = (
                    bare(expected)
                    if arm == "bare"
                    else render(expected, "brief")
                    if arm == "brief"
                    else encode(expected)
                )
                job = Router(t, arm, Fake([text]), len, layout="repository").run()
                self.assertTrue(job["passed"], (t.key, arm))
                if expected.ref:
                    self.assertEqual(job["trace"][0]["resolved"], t.mapping[t.expected.ref])
        self.assertGreater(changed, 0)
