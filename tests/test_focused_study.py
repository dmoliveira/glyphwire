import ast
import unittest
from itertools import permutations

from bench.focused.adapter import attach, revision
from bench.focused.preview import suggest
from bench.focused.report import OUT, analyze
from bench.focused.study import ARMS, MODELS, Project, schedule, span
from bench.imports.study import WHEEL
from glyphwire._json import load


class Focus(unittest.TestCase):
    def packet(
        self,
        caller="from .api import f\nprint(f(value, slot1=flag))",
        dep="def f(value, *, enabled=False): pass",
    ):
        files = {"app/main.py": caller, "app/api.py": dep}
        c = next(
            n
            for n in ast.walk(ast.parse(caller))
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "f"
        )
        return dict(
            result=dict(
                kind="keyword", path="app/main.py", line=c.lineno, passed=False, error="preserve"
            ),
            files=files,
            version=revision(files),
            location=span(c),
        )

    def test_exact_nested(self):
        p = self.packet()
        result = attach(**p)
        self.assertEqual(
            result, p["result"] | dict(call="f(value, slot1=flag)", keyword_only="enabled")
        )
        self.assertIs(attach(**(p | dict(result=result))), result)

    def test_shadowing(self):
        for text in (
            "f = other",
            "def g(f): pass",
            "from .other import f",
            "from .other import *",
            "import data as f",
            "def f(): pass",
            "class f: pass",
            "for f in []: pass",
            "match v:\n case f: pass",
        ):
            with self.subTest(text=text):
                p = self.packet(f"from .api import f\n{text}\nf(value, slot1=flag)")
                self.assertIs(attach(**p), p["result"])
        for dep in (
            "def f(*args, **kwargs): pass",
            "def f(x,flag): pass",
            "@unknown\ndef f(x, *, flag): pass",
            "def f(x, *, flag): pass\nf = other",
            "def f(",
        ):
            p = self.packet(dep=dep)
            self.assertIs(attach(**p), p["result"])

    def test_abstain(self):
        p = self.packet()
        for key, value in [
            ("location", None),
            ("location", (2, 0, 2, 1)),
            ("version", "old"),
            ("files", {}),
            ("files", p["files"] | {"app/api.py": "new"}),
        ]:
            self.assertIs(attach(**(p | {key: value})), p["result"])
        for edit in (dict(kind="type"), dict(passed=True), dict(line=42), dict(path="../other.py")):
            result = p["result"] | edit
            self.assertIs(attach(**(p | dict(result=result))), result)

    def test_suggest_only_one_remaining_label(self):
        self.assertEqual(suggest(**self.packet()), dict(old="slot1", new="enabled"))
        dep = "def f(value, *, enabled=False, quiet=False): pass"
        self.assertIsNone(suggest(**self.packet(dep=dep)))
        for labels in ["enabled=flag", "bad=x, other=y", "enabled=x, enabled=y", "**opts"]:
            p = self.packet("from .api import f\nf(value, " + labels + ")", dep)
            self.assertIsNone(suggest(**p))
        p = self.packet("from .api import f\nf(value, quiet=x, wrong=y)", dep)
        self.assertEqual(suggest(**p), dict(old="wrong", new="enabled"))

    def test_all_orders(self):
        plans = list(schedule())
        self.assertEqual(len(plans), 36)
        for m in MODELS:
            seq = [p["arm"] for p in plans if p["model"] == m]
            self.assertCountEqual(
                [tuple(seq[i : i + 3]) for i in range(0, 18, 3)], list(permutations(ARMS))
            )

    @unittest.skipUnless(WHEEL.exists(), "optional Rich wheel")
    def test_once_per_session(self):
        ws = Project("rows", "keys")
        packets = [load(ws.call("run_tests", {})) for i in range(2)]
        self.assertEqual([sum("keyword_only" in r for r in group) for group in packets], [1, 0])
        self.assertTrue(all("call" in r for group in packets for r in group))
        self.assertNotIn("keyword_only", Project("rows", "calls").call("run_tests", {}))

    @unittest.skipUnless(
        WHEEL.exists() and (OUT / "trials.jsonl").exists(), "optional archive and Rich wheel"
    )
    def test_archive(self):
        raw = (OUT / "trials.jsonl").read_bytes()
        self.assertEqual(analyze(raw), load((OUT / "summary.json").read_text()))
        with self.assertRaises(ValueError):
            analyze(raw.replace(b'"result":"', b'"result":"wrong', 1))
