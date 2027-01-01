import unittest
from collections import Counter

from bench.dispatch.preview import audit, locate
from bench.dispatch.report import OUT, analyze, select
from bench.dispatch.route import example, revision, route, span
from bench.dispatch.study import (
    ARMS,
    MODELS,
    PINS,
    POLICY,
    ROOT,
    TASKS,
    project,
    schedule,
    snapshot,
)
from glyphwire._json import load

WHEELS = all((ROOT / p).exists() for p in PINS)


class Dispatch(unittest.TestCase):
    def test_crossed(self):
        plans = list(schedule())
        self.assertEqual(POLICY, {"gpt-6-luna": "auto", "gpt-6.1-terra": "keys"})
        self.assertEqual(len(plans), 32)
        for arm in ARMS:
            self.assertEqual(
                Counter((p["task"], p["model"], p["pos"]) for p in select(plans, arm)),
                Counter((t, m, i) for t in TASKS for m in MODELS for i in range(2)),
            )
        routed = select(plans, "routed")
        self.assertEqual(len(routed), 16)
        self.assertEqual(len({(p["task"], p["model"], p["rep"]) for p in routed}), 16)
        self.assertEqual(Counter(p["arm"] for p in routed), {"auto": 8, "keys": 8})

    def test_modes(self):
        for m, arm in POLICY.items():
            example_input = example(m)
            self.assertEqual(route(**example_input)["mode"], arm)
            single = example(m, True)
            self.assertEqual(route(**single)["proposal"], dict(old="slot1", new="color"))
            single["files"]["app/api.py"] += "\n"
            self.assertEqual(route(**single), dict(mode="unchanged", result=single["result"]))
        self.assertEqual(route(**example("unknown"))["mode"], "unchanged")

    @unittest.skipUnless(WHEELS, "requires pinned wheel files")
    def test_route_matches_harness(self):
        for task, [(path, line)] in TASKS.items():
            for model, arm in POLICY.items():
                ws = project(task, arm)
                (expected,) = load(ws.call("run_tests", {}))
                plain = project(task, "auto")
                sig = load(plain.call("run_tests", {}))[0]["signature"]
                target = sig.split()[0]
                files = {path: ws.files[path], target: snapshot()[target]}
                result = dict(
                    kind="keyword", passed=False, path=path, line=line, error=expected["error"]
                )
                got = route(model, result, files, revision(files), span(locate(files[path], line)))
                self.assertEqual(got["mode"], arm)
                self.assertEqual(got["result"], expected | dict(kind="keyword", passed=False))

    @unittest.skipUnless(WHEELS, "requires pinned wheel files")
    def test_preview(self):
        observed = audit()
        self.assertEqual(observed["wrong"], 0)
        self.assertEqual(observed, load((OUT / "preview.json").read_text()))

    @unittest.skipUnless(WHEELS and (OUT / "trials.jsonl").exists(), "requires live archive")
    def test_replay(self):
        raw = (OUT / "trials.jsonl").read_bytes()
        self.assertEqual(analyze(raw), load((OUT / "summary.json").read_text()))
        with self.assertRaises(ValueError):
            analyze(raw.replace(b'"result":"', b'"result":"bad', 1))
        with self.assertRaises(ValueError):
            analyze(raw.replace(b'"rep":0', b'"rep":1', 1))
