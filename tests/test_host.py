import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from bench import controls, host
from bench.live import generate_cases, runner, schedule
from tests.test_bench import Fake


class HostTests(unittest.TestCase):
    def test_fresh_table_queries_have_independent_clients(self):
        cases = generate_cases("host", 12, host.SEED, controls.FAMILIES["grids"], 0)
        self.assertEqual(len(cases), 48)
        self.assertEqual(len(list(schedule(cases, ["brief", "wire"], host.SEED, 1))), 192)
        self.assertEqual(sum(t.expected.ref is None for t in cases), 12)
        self.assertIs(runner("host"), host.ThroughClient)
        for t in cases:
            expected = t.expected.ref or "STOP"
            for arm in ("brief", "wire"):
                client = Fake([expected])
                agent = host.ThroughClient(t, arm, client, len, layout="host")
                record = agent.run()
                self.assertEqual(record["tool_calls"], 1)
                self.assertTrue(record["passed"])
                self.assertEqual(record["packet"], "rows" if arm == "wire" else "original")

    def test_fixture_serves_only_a_known_key(self):
        with TemporaryDirectory() as d:
            file = Path(d) / "data.json"
            file.write_text(json.dumps({"sample": "verified"}))
            requests = [
                dict(
                    jsonrpc="2.0",
                    id=i,
                    method="tools/call",
                    params=dict(name="entries", arguments=dict(sample=key)),
                )
                for i, key in enumerate(["sample", str(file)])
            ]
            reply = subprocess.check_output(
                [
                    sys.executable,
                    str(Path(host.__file__).with_name("host_fixture.py")),
                    os.fspath(file),
                ],
                input="".join(json.dumps(x) + "\n" for x in requests),
                text=True,
            )
            found, unknown = map(json.loads, reply.splitlines())
            self.assertEqual(found["result"]["content"][0]["text"], "verified")
            self.assertIn("error", unknown)
