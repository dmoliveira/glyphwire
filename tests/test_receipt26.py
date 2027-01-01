import unittest
from collections import Counter
from itertools import groupby

from bench.receipt26.grade import replay
from bench.receipt26.index import read
from bench.receipt26.study import TASKS, Session, parse, schedule


class Receipt(unittest.TestCase):
    def setUp(self):
        self.files = read()["intersection"]
        self.path = next(iter(self.files))
        self.raw = '[[916,"    return []"]]'
        self.state = Session("intersection", self.files)

    def begin(self):
        self.state.call("find_definition", {"symbol": "intersection"}, None)
        self.state.call("read_source", {"path": self.path}, None)

    def candidate(self, passed):
        def result(k, raw):
            return parse(k, raw) | dict(
                check="evaluated", failed=[] if passed else [0], observed=[["return", "[]"]]
            )

        return self.state.call("check_patch", {"edits": self.raw}, result)

    def test_no_unchecked(self):
        self.assertEqual(self.candidate(True), "Read the source first.")
        self.assertEqual(self.state.resolve("receipt", "OK"), ("unchecked", None))
        self.assertFalse(self.state.seen)
        self.state.call("find_definition", {"symbol": "intersection"}, None)
        self.assertEqual(
            self.state.call("read_source", {"path": "../other.py"}, None), "Unknown path."
        )
        self.assertFalse(self.state.seen)

    def test_receipt(self):
        self.begin()
        self.candidate(False)
        self.assertEqual(self.state.resolve("receipt", "OK"), ("local", None))
        self.candidate(True)
        self.assertEqual(self.state.resolve("receipt", " OK\n"), ("accepted", self.raw))
        for bad in ("", "ok", "OK extra", self.raw):
            self.assertEqual(self.state.resolve("receipt", bad), ("confirmation", None))
        self.assertEqual(self.state.resolve("standard", self.raw), ("accepted", self.raw))
        self.assertEqual(
            self.state.resolve("short", self.raw.replace("[]", "None")), ("mismatch", None)
        )
        self.candidate(False)
        self.assertEqual(len(self.state.attempts), 2)
        other = Session("intersection", self.files)
        self.assertEqual(other.resolve("receipt", "OK"), ("unchecked", None))

    def test_order(self):
        for m in (0, 1):
            jobs = list(schedule(m))
            self.assertEqual(len(jobs), 36)
            orders = Counter()
            for k, group in groupby(jobs, key=lambda j: j[0]["task"]):
                block = list(group)
                self.assertEqual(len({p for _, _, p in block}), 1)
                self.assertIn(TASKS[k]["symbol"], block[0][2])
                orders[tuple(r["arm"] for r, _, _ in block)] += 1
            self.assertEqual(len(orders), 6)
            self.assertEqual(set(orders.values()), {2})

    def test_source_binding(self):
        meta = next(schedule(0))[0]
        r = meta | dict(calls=0, trace=[], output=3, seconds=1, steps=[[20, 0]])
        with self.assertRaises(ValueError):
            replay(r, meta, {self.path: "stale"})

    def test_costs(self):
        from bench.receipt26.report import compare, details, split_paths

        r = dict(
            task="intersection",
            arm="standard",
            model="example",
            steps=[[120, 0], [150, 0], [1500, 0], [1600, 1490]],
            calls=3,
            checks=1,
            clean=True,
            tool_seconds=2,
            seconds=6,
            output=130,
            passed=True,
            status="accepted",
        )
        a = details(r)
        b = details(r | dict(steps=[[82, 0], [112, 0], [1462, 0], [1562, 1452]], output=90))
        sample = compare([(a, b)])
        self.assertEqual(a["tokens"] - b["tokens"], 192)
        self.assertEqual(a["uncached"] - b["uncached"], 154)
        self.assertFalse(sample["extra"])
        split = split_paths([(a, b)])
        self.assertEqual(sum(t["input_saved"] for t in split["turns"]), 152)
        self.assertEqual(split["output_saved"], 40)
        self.assertEqual(split["cache_groups"]["both"]["candidate"]["n"], 1)

    def test_archived(self):
        import json

        from bench.receipt26.index import OUT
        from bench.receipt26.report import analyze

        self.assertEqual(analyze(), json.loads((OUT / "summary.json").read_text()))

    def test_host_and_stop(self):
        import json

        from bench.receipt26 import host_grade, stop
        from bench.receipt26.index import OUT

        self.assertEqual(stop.analyze(), json.loads((OUT / "stop.json").read_text()))
        self.assertEqual(host_grade.analyze(), json.loads((OUT / "host/summary.json").read_text()))

    def test_no_unchecked_stop(self):
        from bench.receipt26.stop import estimate

        with self.assertRaises(ValueError):
            estimate(dict(steps=[[2, 0]], calls=0, trace=[dict(name="read_source")]))
