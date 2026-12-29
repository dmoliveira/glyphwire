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
                elif host == "vibe":
                    [item] = tomllib.loads(raw)["mcp_servers"]
                    self.assertEqual((item["name"], item["transport"]), ("ci-1", "stdio"))
                elif host == "deepseek":
                    [entry] = json.loads(raw)[0]["insert"]
                    self.assertEqual(
                        (entry["id"], entry["name"]), ("mcp-ci-1", "@deepseek-ai/dsh-mcp-client")
                    )
                    item = entry["config"]
                    self.assertEqual((item["serverName"], item["transport"]), ("ci-1", "stdio"))
                elif host == "cline-cli":
                    item = json.loads(raw)["mcpServers"]["ci-1"]["transport"]
                    self.assertEqual(item["type"], "stdio")
                elif host == "opencode":
                    self.assertEqual(json.loads(raw)["mcp"]["servers"]["ci-1"]["command"], command)
                    continue
                else:
                    item = json.loads(raw)["servers" if host == "vscode" else "mcpServers"]["ci-1"]
                self.assertEqual([item["command"], *item["args"]], command)

    def test_readiness_is_opt_in_and_does_not_set_permissions(self):
        for host in ("codex", "codex-app"):
            for required in (False, True):
                packet = render(host, "demo", None, [], demo=True, required=required)
                data = tomllib.loads(packet)["mcp_servers"]["demo"]
                self.assertIs(data.get("required", False), required)
                self.assertEqual(
                    set(data), {"command", "args", "required"} if required else {"command", "args"}
                )
        with self.assertRaises(ValueError):
            render("vibe", "demo", None, [], demo=True, required=True)
        with self.assertRaises(ValueError):
            render("dsh", "a" * 33, None, [], demo=True)

    def test_dialects_accept_install_names(self):
        for long, short in [
            ("deepseek-harness", "deepseek"),
            ("dsh", "deepseek"),
            ("claude-code", "claude"),
            ("github-copilot", "copilot"),
            ("mistral-vibe", "vibe"),
        ]:
            self.assertEqual(
                render(long, "demo", None, [], demo=True),
                render(short, "demo", None, [], demo=True),
            )

    def test_gemini_alias_boundary(self):
        for host in ("gemini", "gemini-cli"):
            with self.assertRaisesRegex(ValueError, "hyphen"):
                render(host, "project_api", None, [], demo=True)
            entry = json.loads(render(host, "project-api", ["find_symbol=json"], ["--", "server"]))
            self.assertEqual(list(entry["mcpServers"]), ["project-api"])
            self.assertIn("find_symbol=json", entry["mcpServers"]["project-api"]["args"])
            self.assertNotIn("trust", entry["mcpServers"]["project-api"])
        self.assertIn(
            "project_api",
            json.loads(render("claude", "project_api", None, [], demo=True))["mcpServers"],
        )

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

    def test_bridge_wait_is_opt_in(self):
        def arguments(*, value=None):
            text = render("codex", "checks", None, [], demo=True, required=True, startup_wait=value)
            return tomllib.loads(text)["mcp_servers"]["checks"]["args"]

        self.assertNotIn("--startup-wait", arguments())
        for n in (0, 0.25, 15, 60):
            args = arguments(value=n)
            pos = args.index("--startup-wait")
            self.assertEqual(args[pos + 1 : pos + 3], [str(n), "--"])
        for bad in (True, "1", 60.1, -1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                arguments(value=bad)
        with self.assertRaisesRegex(ValueError, "tokenizer"):
            render("claude", "lookup", None, [], symbols=["a.py"], startup_wait=5)
