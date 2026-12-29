import json
import unittest
from pathlib import Path

from bench.read_changes import EQUIVALENT, FAULTS, OUTSIDE, changes
from glyphwire import ReadContract
from glyphwire.config import render
from tests.test_read_server import EVENTS, GOOD, SPEC, invoke


class Receipts(unittest.TestCase):
    def test_source_references(self):
        for f in changes(size=2):
            before = ReadContract(f.policy)
            after = ReadContract(f.supplied)
            receipt = before.receipt(f.original)
            reply = after.verify(f.packet, receipt)
            if f.kind in EQUIVALENT:
                self.assertEqual(reply, f.target)
                self.assertEqual(after.receipt(f.packet), receipt)
            if f.kind in FAULTS:
                self.assertEqual(reply["status"], "defer")
            if f.kind in OUTSIDE:
                bad_reference = after.receipt(f.packet)
                self.assertNotEqual(bad_reference, receipt)
                self.assertNotEqual(after.verify(f.packet, bad_reference), f.target)

    def test_no_silent_fallback_without_a_reference(self):
        r = ReadContract(json.loads(SPEC.read_bytes()))
        events = json.loads(EVENTS.read_bytes())
        for receipt in (None, "", "GW", True, [], "gw1-" + "0" * 64):
            self.assertEqual(r.verify(events, receipt), dict(status="defer", reason="receipt"))
        unknown = events | {"complete": False}
        with self.assertRaises(ValueError):
            r.receipt(unknown)
        self.assertEqual(r.verify(unknown, r.receipt(events))["reason"], "incomplete")

    def test_reproducible_cli_and_pin(self):
        data = EVENTS.read_bytes()
        rc = ["--contract", SPEC]
        receipt = invoke(*rc, "--receipt", stdin=data).stdout.decode().strip()
        self.assertEqual(
            receipt, "gw1-aeb3b67039ef5266baa50b93db05c30975502ad4088dfda3a521f3d188dfaa37"
        )
        call = [*rc, "--expect", receipt]
        self.assertEqual(json.loads(invoke(*call, stdin=data).stdout), GOOD)
        result = invoke(*call, stdin=data.replace(b"failed", b"passed"))
        self.assertEqual(json.loads(result.stdout), dict(status="defer", reason="receipt"))
        for a in (["--receipt"], ["--expect", receipt], [*call, "--receipt"]):
            self.assertEqual(invoke(*a, stdin=data, code=2).stdout, b"")
        flags = dict(reads=EVENTS, contract=SPEC)
        out = json.loads(render("generic", "gw", [], [], expect=receipt, **flags))
        args = out["mcpServers"]["gw"]["args"]
        self.assertEqual(
            args[-6:],
            [
                "--serve",
                str(EVENTS.resolve()),
                "--contract",
                str(SPEC.resolve()),
                "--expect",
                receipt,
            ],
        )
        with self.assertRaises(ValueError):
            render("codex", "gw", [], [], expect=receipt, reads=EVENTS)
        with self.assertRaises(ValueError):
            render("codex", "gw", [], [], expect="", **flags)
        self.assertTrue(Path(args[-3]).exists())
