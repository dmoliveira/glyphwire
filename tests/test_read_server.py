import json
import os
import subprocess
import sys
import tomllib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from bench.read_faults import deliveries
from bench.read_inventory import TYPES
from glyphwire import ReadContract
from glyphwire._json import MAX_BYTES, dump
from glyphwire.config import HOSTS, render
from glyphwire.read_server import NAME, call, json_file, snapshot_file

SPEC = Path("examples/read-contract.json")
EVENTS = Path("examples/read-delivery.json")
MENU = Path("examples/read-menu.json")
GOOD = {"status": "answer", "value": "linux"}


def invoke(*args, stdin=b"", code=0):
    p = subprocess.run(
        [sys.executable, "-m", "glyphwire", "read", *args],
        input=stdin,
        capture_output=True,
        timeout=60,
    )
    if p.returncode != code:
        raise AssertionError((p.returncode, p.stderr[:280]))
    return p


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads(SPEC.read_text())
        self.frame = json.loads(EVENTS.read_text())

    def test_pairing(self):
        for sample in deliveries(3):
            output = ReadContract(sample.contract).check(sample.delivery)
            if sample.kind in TYPES["valid"]:
                self.assertEqual(output, sample.target)
            if sample.kind in TYPES["detectable"]:
                self.assertEqual(output["status"], "defer")
            if sample.kind == "altered_state":
                self.assertNotEqual(output, sample.target)
                self.assertNotEqual(output["status"], "defer")

    def test_query_is_bound_and_immutable(self):
        spec = self.spec
        bound = ReadContract(spec)
        q = spec["query"]
        self.assertEqual(bound.check(self.frame), GOOD)
        self.assertEqual(bound.check(self.frame | {"query": q | {"mode": "one"}}), GOOD)
        spec["expected"].clear()
        spec["scope"]["run"] = 2
        q["optional"]["latest"] = 1
        self.assertEqual(
            bound.check(self.frame | {"query": q}), dict(status="defer", reason="question")
        )
        self.assertEqual(bound.check(self.frame), GOOD)
        for item in (
            None,
            [],
            True,
            {**self.frame, "complete": False},
            self.frame | {"query": {}},
            self.frame | {"unrelated": 1},
            self.frame | {"rows": []},
            self.frame | {"rows": [{}]},
        ):
            self.assertEqual(bound.check(item)["status"], "defer")

    def test_invalid_contract(self):
        for k in self.spec:
            with self.assertRaises(ValueError):
                ReadContract({a: b for a, b in self.spec.items() if a != k})
        for change in (
            dict(index="../"),
            dict(scope={"attempt": 3}),
            dict(scope={}),
            dict(scope={"run": None}),
            dict(expected=[]),
            dict(expected=["A", "A"]),
            dict(expected=[1, "A"]),
            dict(expected=[False]),
            dict(expected=[""]),
            dict(expected=list(range(4097))),
            dict(expected=[1.0]),
            dict(expected=["x\n"]),
            dict(unknown=1),
            dict(query={"select": "job", "where": {}}),
        ):
            with self.assertRaises(ValueError):
                ReadContract(self.spec | change)

    def test_independent_type_and_ids(self):
        spec = self.spec | {"expected": [1, 2, 3], "scope": {"run": True}}
        bound = ReadContract(spec)
        for i, row in enumerate(self.frame["rows"], 1):
            row.update(attempt=i, run=True)
        self.assertEqual(bound.check(self.frame), GOOD)
        self.frame["rows"][0]["attempt"] = True
        self.assertEqual(bound.check(self.frame)["reason"], "inventory")
        self.frame["rows"][0].update(attempt=1, run=1)
        self.assertEqual(bound.check(self.frame)["reason"], "snapshot")


class ServerTests(unittest.TestCase):
    def test_menu_and_one_shot(self):
        for args, stdin, expected in [
            ([], Path("examples/read.json"), GOOD),
            (["--key", "failed", "--key", "failed_latest"], MENU, GOOD),
            (["--key", "failed", "--key", "skipped"], MENU, dict(status="defer", reason="intent")),
            (["--key", "timeout"], MENU, dict(status="defer", reason="scope")),
            (["--key", "skipped"], MENU, {"status": "missing"}),
            (["--contract", SPEC], EVENTS, GOOD),
        ]:
            self.assertEqual(json.loads(invoke(*args, stdin=stdin.read_bytes()).stdout), expected)
        self.assertEqual(invoke("--contract", SPEC, "--key", "a", code=2).stdout, b"")
        for bad in (b'{"secret":"abc","secret":"def"}', b"\xff", b"x" * (MAX_BYTES + 1)):
            p = invoke(stdin=bad, code=2)
            self.assertFalse(p.stdout)
            self.assertNotIn(b"secret", p.stderr)

    def test_closed_protocol_and_no_selection_in_bound_mode(self):
        for command, cases, valid in [
            (
                [MENU],
                [
                    {"key": "failed"},
                    {"key": "deleted"},
                    {"key": "failed", "path": "abc"},
                    {"key": []},
                    [],
                    {},
                    {"key": "skipped"},
                ],
                {0: GOOD, 6: {"status": "missing"}},
            ),
            (
                [EVENTS, "--contract", SPEC],
                [{}, {"key": "failed"}, {"select": "job"}, {"path": "abc"}, [], {}],
                {0: GOOD, 5: GOOD},
            ),
        ]:
            wire = [
                dict(jsonrpc="2.0", method="notifications/initialized"),
                dict(jsonrpc="2.0", id=40, method="initialize"),
                dict(jsonrpc="2.0", id=41, method="ping"),
                dict(jsonrpc="2.0", id=42, method="tools/list"),
                dict(jsonrpc="2.0", id=43, method="resources/read"),
                dict(jsonrpc="2.0", id=44, method="tools/call", params={"name": "other"}),
                *[
                    dict(
                        jsonrpc="2.0",
                        id=i,
                        method="tools/call",
                        params={"name": NAME, "arguments": args},
                    )
                    for i, args in enumerate(cases)
                ],
            ]
            encoded = ("\n".join(map(dump, wire)) + "\n").encode()
            p = invoke("--serve", *command, stdin=encoded)
            self.assertNotIn(b"windows", p.stdout)
            self.assertNotIn(b"abc", p.stdout)
            self.assertNotIn(b"examples/", p.stdout)
            res = {r["id"]: r for r in map(json.loads, p.stdout.splitlines())}
            self.assertEqual(len(res), len(wire) - 1)
            self.assertEqual(res[41]["result"], {})
            (tool,) = res[42]["result"]["tools"]
            self.assertEqual(tool["name"], NAME)
            self.assertTrue(tool["annotations"]["readOnlyHint"])
            self.assertFalse(tool["inputSchema"]["additionalProperties"])
            fields = tool["inputSchema"]["properties"]
            self.assertEqual(list(fields), ["key"] if command == [MENU] else [])
            for idx in (43, 44):
                self.assertEqual(res[idx]["error"]["code"], -32601)
            for i in range(len(cases)):
                if i in valid:
                    self.assertEqual(json.loads(res[i]["result"]["content"][0]["text"]), valid[i])
                else:
                    self.assertEqual(res[i]["error"]["code"], -32602)

    def test_read_once_and_reject_unsafe_file_types(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            data = root / "read table.json"
            data.write_bytes(MENU.read_bytes())
            _, _, menu = snapshot_file(data)
            data.write_text('{"invalid":null}')
            result = call(menu, "tools/call", {"name": NAME, "arguments": {"key": "failed"}})
            self.assertEqual(json.loads(result["content"][0]["text"]), GOOD)
            for path in (root, root / "not.json", root / "other.csv"):
                with self.assertRaises(ValueError):
                    json_file(path)
            for bad in (b"{}", b"{", b"x" * (MAX_BYTES + 1), b'{"a":1,"a":true}'):
                data.write_bytes(bad)
                with self.assertRaises(ValueError):
                    snapshot_file(data)
            if os.name != "nt":
                linked = root / "alias.json"
                linked.symlink_to(MENU.resolve())
                with self.assertRaises(ValueError):
                    json_file(linked)
                fifo = root / "pipe.json"
                os.mkfifo(fifo)
                with self.assertRaises(ValueError):
                    json_file(fifo)

    def test_each_host_renders_only_the_approved_tool(self):
        for host in HOSTS:
            for source, policy in ((MENU, None), (EVENTS, SPEC)):
                raw = render(host, "gw", [], [], reads=source, contract=policy, use_path=True)
                self.assertIn(str(source.resolve()).replace("\\", "\\\\"), raw)
                self.assertNotIn("checks", raw)
                if policy:
                    self.assertIn("--contract", raw)
                if host == "copilot":
                    self.assertEqual(json.loads(raw)["mcpServers"]["gw"]["tools"], [NAME])
                elif host in {"codex", "codex-app", "vibe"}:
                    tomllib.loads(raw)
                else:
                    json.loads(raw)
        for args in (
            dict(reads=MENU, demo=True),
            dict(reads=MENU, symbols=["test.py"]),
            dict(reads=MENU, startup_wait=0),
            dict(contract=SPEC),
            dict(reads="missing.json"),
            dict(reads=MENU, contract=MENU),
        ):
            with self.assertRaises(ValueError):
                render("codex", "gw", [], [], **args)
        with self.assertRaises(ValueError):
            render("claude", "gw", ["x"], ["--", "cli"], reads=MENU)
