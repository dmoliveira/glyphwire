import json
import unittest
from unittest.mock import patch

from bench import git_tool, host, symbols
from bench.agent import HOLD
from bench.live import generate_cases, runner, schedule
from glyphwire import expand_compact


class CodeNavigationTests(unittest.TestCase):
    def test_indexes_and_answers(self):
        cases = generate_cases("symbols", 12, symbols.SEED, list(symbols.QUESTIONS), 0)
        self.assertEqual(len(cases), 48)
        self.assertEqual(sum(c.expected == HOLD for c in cases), 12)
        self.assertIs(runner("symbols"), host.ThroughClient)
        self.assertEqual(
            len(list(schedule(cases, ["brief", "text", "wire"], symbols.SEED, 1))), 288
        )
        for task in cases:
            self.assertEqual(host.arguments(task, "symbols"), {"scope": task.family})
            raw = host.packet(task, "symbols", "brief", len)
            short = host.packet(task, "symbols", "text", len)
            self.assertEqual(json.loads(raw), task.rows)
            self.assertEqual(expand_compact(host.packet(task, "symbols", "wire", len), "tree"), raw)
            self.assertEqual(len(short.splitlines()), len(task.rows))
            for row, letter, line in zip(task.rows, task.ids, short.splitlines(), strict=True):
                self.assertEqual(row["id"], letter)
                self.assertEqual(
                    line.split(), [letter, f"{row['path']}:{row['line']}", row["kind"], row["name"]]
                )
            if task.expected != HOLD:
                self.assertIn(task.expected.ref, task.ids)

    def test_input_cannot_change_the_git_command(self):
        with patch("bench.git_tool.subprocess.check_output") as run:
            for data in [
                {"scope": "../outside"},
                {"scope": "encoding", "flag": "anything"},
                {"scope": ["encoding"]},
            ]:
                with self.assertRaises(ValueError):
                    git_tool.invoke("tools/call", {"name": "entries", "arguments": data}, False)
            run.assert_not_called()
            run.return_value = f"{git_tool.REV}:glyphwire/mcp.py:1:def check():\n"
            self.assertEqual(git_tool.search("adapters")[0]["name"], "check")
            command = run.call_args.args[0]
            self.assertIn(git_tool.REV, command)
            self.assertEqual(command[command.index("--") + 1 :], git_tool.SCOPES["adapters"])
