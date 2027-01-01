import ast
import unittest
from collections import Counter
from unittest.mock import patch

from bench.discovery import study
from bench.discovery.scan import candidates, index


class Discovery(unittest.TestCase):
    def test_required_and_optional(self):
        sig = index(ast.parse("def f(a,/,b=1,*,x,y=2): pass"))[0]["f"]
        self.assertEqual(candidates(sig, 1, []), ["x"])
        self.assertEqual(candidates(sig, 0, ["x"]), [])
        self.assertEqual(candidates(sig, 1, ["x"]), ["b", "y"])
        self.assertEqual(candidates(sig, 2, ["x"]), ["y"])
        self.assertEqual(candidates(sig, 1, ["x", "x"]), [])

    def test_defer(self):
        for s in (
            "@wrap\ndef f(x): pass",
            "def f(**kw): pass",
            "def f(x): pass\nf=other",
            "def f(x): pass\ndef g(f): pass",
            "from .api import *\ndef f(x): pass",
        ):
            self.assertNotIn("f", index(ast.parse(s))[0])
        self.assertEqual(index(ast.parse("from .api import f"))[1], {"f": "api"})
        self.assertEqual(index(ast.parse("from .api import f as g"))[1], {})

    def test_reuse_key(self):
        item = dict(file="a.py", fn="f", value="x", known=[], choices=["x", "y"])
        batch = [
            ("pkg", item),
            ("pkg", item | dict(line=7)),
            ("other", item),
            ("pkg", item | dict(known=["z"])),
        ]
        rows, ids = study.pack(batch, "reuse")
        self.assertEqual(ids, [0, 0, 1, 2])
        self.assertEqual(study.decode('[" x","y","x"]', rows), ["x", "y", "x"])
        for bad in ('["x"]', '["x","y",true]', '["x","y","z"]', '["x","y","x\\n"]'):
            self.assertIsNone(study.decode(bad, rows))

    def test_balanced(self):
        with patch.object(study, "batches", return_value=[None] * 6):
            schedule = list(study.plan())
        for m in study.MODELS:
            self.assertEqual(
                Counter(p["arm"] for p in schedule if p["model"] == m), dict(all=6, reuse=6)
            )
            self.assertEqual(
                Counter(p["arm"] for p in schedule[::2] if p["model"] == m), dict(all=3, reuse=3)
            )
