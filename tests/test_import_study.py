import unittest
from collections import Counter
from unittest.mock import patch

from bench.imports.coverage import audit
from bench.imports.report import OUT, analyze
from bench.imports.study import MODELS, TASKS, WHEEL, Project, hint, schedule
from glyphwire._json import load


class ImportStudy(unittest.TestCase):
    def test_schedule(self):
        rows = list(schedule())
        self.assertEqual(len(rows), 24)
        self.assertEqual(len({(r["model"], r["task"], r["arm"]) for r in rows}), 24)
        for m in MODELS:
            for size in (1, 2):
                count = Counter(
                    r["arm"]
                    for r in rows
                    if r["pos"] == 0 and r["model"] == m and len(TASKS[r["task"]]) == size
                )
                self.assertEqual(count, {"paths": size, "auto": size})

    def test_lookup(self):
        files = {
            "a/b.py": "from .lib import f, g\nf(x, slot1=y)",
            "a/lib.py": "def f(x, *, title): pass",
        }

        def get():
            return hint(files, "a/b.py", 2)

        self.assertEqual(get(), "a/lib.py f(x, *, title)")
        for src in [
            "from .lib import f\nf(g(x))",
            "from .lib import f\nf(x); f(y)",
            "from .lib import g as f\nf(x)",
            "from .missing import f\nf(x)",
            "from .lib import f\nobj.f(x)",
        ]:
            files["a/b.py"] = src
            self.assertIsNone(get())
        files["a/b.py"] = "from .lib import f\nf(x)"
        for src in ["@wrap\ndef f(x): pass", "def f(x): pass\ndef f(y): pass"]:
            files["a/lib.py"] = src
            self.assertIsNone(get())

    def test_coverage_distinguishes_nested_calls(self):
        files = {
            "demo/use.py": "from .lib import f\nf(a=x)\nprint(f(a=y))",
            "demo/lib.py": "def f(*, a): pass",
        }
        counts = audit(files)["demo"]
        self.assertEqual(counts["calls"], 3)
        self.assertEqual(counts["keyword_line_candidates"], 1)
        self.assertEqual(counts["keyword_span_candidates"], 2)

    def test_two_files(self):
        files = {
            path: "from .lib import f\n" + "\n" * (line - 2) + "f(x, title=y)\n"
            for path, line in TASKS["rows"]
        }
        files["glyphwire/lib.py"] = "def f(x, *, title): pass"
        with patch("bench.imports.study.source", return_value=files):
            ws = Project("rows", "auto")
            failures = load(ws.call("run_tests", {}))
            self.assertEqual(len(failures), 2)
            self.assertEqual(sum("signature" in f for f in failures), 1)
            for p in ws.lines:
                self.assertIn("slot1", ws.call("context", dict(path=p)))
                self.assertEqual(
                    ws.call("rename", dict(path=p, labels="title()")), "Invalid labels"
                )
                self.assertEqual(ws.call("rename", dict(path=p, labels="title")), "Saved")
                self.assertFalse(ws.green)
            self.assertEqual(ws.call("run_tests", {}), "[]")
            self.assertEqual(ws.files, files)
            self.assertTrue(ws.green)

    @unittest.skipUnless(
        WHEEL.exists() and (OUT / "trials.jsonl").exists(), "optional pinned Rich wheel and archive"
    )
    def test_archive(self):
        raw = (OUT / "trials.jsonl").read_bytes()
        self.assertEqual(analyze(raw), load((OUT / "summary.json").read_text()))
        with self.assertRaises(ValueError):
            analyze(raw.replace(b'"result":"', b'"result":"bad', 1))
