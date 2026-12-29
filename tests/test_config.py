import json
import subprocess
import sys
import tomllib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire.config import HOSTS, render


class ConfigChecks(unittest.TestCase):
    def test_argv_survives_all_dialects(self):
        server = ["--", "/Project A/py", "worker script.py", "--label", 'space "𝄞" slash\\']
        command = [
            "glyphwire",
            "mcp",
            "--tool",
            "checks=json",
            "--tool",
            "metrics=lookup",
            *server,
        ]
        for host in HOSTS:
            with self.subTest(host=host):
                raw = render(host, "ci-1", ["checks", "metrics=lookup"], server, use_path=True)
                if host in ("codex", "codex-app"):
                    item = tomllib.loads(raw)["mcp_servers"]["ci-1"]
                elif host == "opencode":
                    self.assertEqual(json.loads(raw)["mcp"]["servers"]["ci-1"]["command"], command)
                    continue
                else:
                    item = json.loads(raw)["servers" if host == "vscode" else "mcpServers"]["ci-1"]
                self.assertEqual([item["command"], *item["args"]], command)

    def test_invalid(self):
        for args in [
            ("test", [], []),
            ("bad.name", ["a"], ["--", "srv"]),
            ("test", ["a=trace"], ["--", "srv"]),
            ("test", ["a", "a=rows"], ["--", "srv"]),
            ("test", ["a"], ["srv"]),
            ("test", ["a"], ["--", "s\nx"]),
            ("test", ["a"], ["--"]),
        ]:
            with self.assertRaises(ValueError):
                render("codex", *args)

    def test_no_settings_written(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as tmp:
            cmd = [
                sys.executable,
                "-c",
                f"import sys;sys.path.insert(0,{str(root)!r});from glyphwire.cli import main;main()",
                "config",
                "--host",
                "claude",
                "--demo",
            ]
            config = json.loads(subprocess.check_output(cmd, cwd=tmp))
            data = config["mcpServers"]["glyphwire"]
            self.assertEqual(data["command"], sys.executable)
            self.assertEqual(data["args"][-1], "fixture")
            self.assertEqual(list(Path(tmp).iterdir()), [])
