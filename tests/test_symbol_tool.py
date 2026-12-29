import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire import symbols
from glyphwire.config import render


class ExactToolTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        first = self.root / "file with spaces.py"
        self.files = [first.name, "other.py"]
        first.write_text("""raise SystemExit('must never execute this module')
class Account:
    def hidden(self): pass
async def use(): pass
def shared(): pass
""")
        (self.root / "other.py").write_text("class shared: pass\ndef other(): pass\n")

    def test_results_and_literal_handling(self):
        idx = symbols.snapshot(self.root, self.files)
        self.assertEqual(symbols.find(idx, "shared"), {"status": "ambiguous", "matches": 2})
        self.assertEqual(
            symbols.find(idx, "Account"),
            {"status": "found", "path": self.files[0], "kind": "class", "line": 2},
        )
        self.assertEqual(symbols.find(idx, "use")["kind"], "async def")
        for item in ("account", "absent", "hidden"):
            self.assertEqual(symbols.find(idx, item), {"status": "missing"})
        for item in (None, False, {}, "file.py", "../other", "a+b", "for", "x" * 513):
            self.assertRaises(ValueError, symbols.find, idx, item)
        (self.root / "other.py").write_text("def replacement(): pass")
        self.assertEqual(symbols.find(idx, "replacement"), {"status": "missing"})

    def test_untrusted_paths_and_invalid_sources(self):
        for paths in (
            [],
            ["../other.py"],
            ["abc.txt"],
            ["other.py", "other.py"],
            [str(self.root / "other.py")],
            ["x.py"] * 129,
        ):
            self.assertRaises(ValueError, symbols.snapshot, self.root, paths)
        for source in [b"this is invalid!!", b"x" * (symbols.MAX_BYTES + 1), b"\xff"]:
            (self.root / "bad.py").write_bytes(source)
            self.assertRaises(ValueError, symbols.snapshot, self.root, ["bad.py"])
        if os.name != "nt":
            (self.root / "link.py").symlink_to(self.root / "other.py")
            self.assertRaises(ValueError, symbols.snapshot, self.root, ["link.py"])

    def test_stdio_protocol_rejects_model_paths(self):
        calls = [
            {
                "jsonrpc": "2.0",
                "id": i,
                "method": "tools/call",
                "params": {"name": "find_symbol", "arguments": a},
            }
            for i, a in enumerate(
                [
                    {"name": "Account", "path": "other.py"},
                    {"name": "../a.py"},
                    {"name": "other"},
                    {"name": "use"},
                ]
            )
        ]
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "glyphwire",
                "symbols",
                "--root",
                str(self.root),
                "--",
                *self.files,
            ],
            capture_output=True,
            text=True,
            check=True,
            input="".join(json.dumps(m) + "\n" for m in calls),
            timeout=60,
        )
        replies = list(map(json.loads, result.stdout.splitlines()))
        self.assertEqual([m["id"] for m in replies], [0, 1, 2, 3])
        self.assertEqual([m["error"]["code"] for m in replies[:2]], [-32602, -32602])
        self.assertEqual(json.loads(replies[2]["result"]["content"][0]["text"])["line"], 2)
        self.assertNotIn("SystemExit", result.stdout)

    def test_only_find_is_advertised(self):
        args = ["glyphwire/actions.py", "glyphwire/selection.py"]
        data = json.loads(render("copilot", "source", [], [], symbols=args))["mcpServers"]["source"]
        self.assertEqual(data["tools"], ["find_symbol"])
        self.assertNotIn("mcp", data["args"])
        self.assertEqual(data["args"][-2:], args)
        self.assertRaises(ValueError, render, "codex", "source", [], [], demo=True, symbols=args)
        self.assertRaises(
            ValueError, render, "codex", "source", ["jobs"], ["--", "anything"], symbols=args
        )
        self.assertRaises(ValueError, render, "codex", "source", [], [], symbols=["../escape.py"])
