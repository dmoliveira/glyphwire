import ast
import unittest
from collections import Counter

from bench.dispatch.study import PINS, ROOT
from bench.focused.adapter import revision
from bench.focused.study import span
from bench.unique_binding.audit import audit, sample
from bench.unique_binding.report import OUT, analyze, mix
from bench.unique_binding.resolve import resolve
from bench.unique_binding.scan import scan
from bench.unique_binding.study import CASES, MODELS, decision, digest, project, schedule
from glyphwire._json import load

WHEELS = all((ROOT / p).exists() for p in PINS)


class Binding(unittest.TestCase):
    def test_required_beats_optional(self):
        p = sample("abc", "ab", "a", ["wrong"])
        self.assertEqual(resolve(**p)["new"], "b")
        self.assertIsNone(resolve(**sample("abc", "a", "a", ["wrong"])))
        self.assertIsNone(resolve(**sample("abc", "abc", "a", ["wrong"])))
        self.assertIsNone(resolve(**sample("abc", "abc", "a", ["x", "y"])))
        self.assertIsNone(resolve(**sample("abc", "ab", "a", ["a"])))

    def test_no_untrusted_edits(self):
        p = sample("ab", "ab", "a", ["wrong"])
        for edit in [dict(operation="fix"), dict(passed=True), dict(kind="unknown")]:
            self.assertIsNone(resolve(**(p | dict(result=p["result"] | edit))))
        for k, v in [("location", (2, 1, 2, 9)), ("version", "stale")]:
            self.assertIsNone(resolve(**(p | {k: v})))
        for dep in [
            "def draw(*, a, b, **kw): pass",
            "@wrapped\ndef draw(*, a, b): pass",
            "def draw(*, a, b): pass\ndraw = other",
        ]:
            files = p["files"] | {"demo/api.py": dep}
            self.assertIsNone(resolve(**(p | dict(files=files, version=revision(files)))))

    def test_multibyte(self):
        p = sample("ab", "ab", "a", ["wrong"])
        text = "from .api import draw\nπ = draw(a='é', wrong=2) # preserve\r\n"
        p["files"]["demo/main.py"] = text
        p.update(version=revision(p["files"]), location=span(ast.parse(text).body[1].value))
        self.assertEqual(resolve(**p)["restored"], text.replace("wrong", "b"))

    def test_schedule(self):
        rows = list(schedule())
        self.assertEqual(len(rows), 32)
        self.assertEqual(len({(r["model"], r["task"], r["policy"]) for r in rows}), 32)
        for m in MODELS:
            for subset in [list(CASES)[:4], list(CASES)[4:]]:
                self.assertEqual(
                    Counter(
                        r["pos"]
                        for r in rows
                        if r["model"] == m and r["policy"] == "gate" and r["task"] in subset
                    ),
                    {0: 2, 1: 2},
                )

    def test_oracle(self):
        self.assertEqual(audit(), load((OUT / "audit.json").read_text()))

    @unittest.skipUnless(WHEELS, "requires study 07 wheels")
    def test_scan(self):
        self.assertEqual(scan(), load((OUT / "scan.json").read_text()))
        for i, t in enumerate(CASES):
            w = project(t, "keys")
            proposal = decision(w)
            if i < 4:
                self.assertEqual(proposal["result"], digest(w.original[w.target]))
            else:
                self.assertIsNone(proposal)

    @unittest.skipUnless(WHEELS and (OUT / "trials.jsonl").exists(), "requires study archive")
    def test_archive(self):
        raw = (OUT / "trials.jsonl").read_bytes()
        report = analyze(raw)
        self.assertEqual(report, load((OUT / "summary.json").read_text()))
        self.assertEqual(mix(report["groups"], 0.5), report["groups"]["combined"]["savings"])
        with self.assertRaises(ValueError):
            analyze(raw.replace(b'"result":"', b'"result":"bad', 1))
        with self.assertRaises(ValueError):
            analyze(raw.replace(b'"old":"slot', b'"old":"bad', 1))
