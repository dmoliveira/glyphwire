import json
import tempfile
import unittest
from pathlib import Path

from bench.dispatch.study import PINS, ROOT
from bench.operation_coverage.corpus import fingerprint
from bench.operation_coverage.local import count
from bench.operation_coverage.operations import OUT, candidate, requirements, summary
from bench.operation_coverage.report import analyze, exact


class Coverage(unittest.TestCase):
    def test_unique_only(self):
        for paths in [[], [("pkg/__init__.py", 3)], [("pkg/a.py", 1), ("pkg/b.py", 1)]]:
            self.assertIsNone(candidate(dict(candidates=paths)))
        self.assertEqual(candidate(dict(candidates=[("pkg/a.py", 3)])), "a")

    def test_fingerprint(self):
        self.assertEqual(fingerprint("x=1"), fingerprint("x = 1"))
        for text in ("x=2 # a", "x=1 # b", "\nx=1 # a"):
            self.assertNotEqual(fingerprint("x=1 # a"), fingerprint(text))

    def test_typed(self):
        self.assertFalse(exact("true", 1))
        self.assertFalse(exact("unknown", 1))
        self.assertTrue(exact(" [ 1 ] ", [1]))

    def test_local(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example"
            path.write_text(
                json.dumps(
                    dict(
                        payload=dict(
                            type="custom_tool_call",
                            name="exec",
                            input="ruff format private.py; mypy private.py",
                        )
                    )
                )
            )
            stats = count([path])
            self.assertNotIn("private", str(stats))
            self.assertEqual(stats["calls"], dict(any=1, format=1, total=1, type_check=1))

    @unittest.skipUnless(all((ROOT / f).exists() for f in PINS), "requires pinned wheels")
    def test_evidence(self):
        data = json.loads((OUT / "corpus.json").read_text())
        self.assertEqual(
            summary(data, requirements()), json.loads((OUT / "overview.json").read_text())
        )
        raw = (OUT / "trials.jsonl").read_bytes()
        self.assertEqual(
            json.loads(json.dumps(analyze(raw))), json.loads((OUT / "summary.json").read_text())
        )
        with self.assertRaises(ValueError):
            analyze(raw.replace(b'"hash":"', b'"hash":"invalid', 1))
