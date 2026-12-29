import copy
import itertools
import json
import unittest
from pathlib import Path

from bench.read_audit import upper
from bench.read_cases import cases, false_contracts, reference
from glyphwire import CalibratedMenu, ReadMenu, checked_read
from glyphwire._json import MAX_BYTES, MAX_INT
from glyphwire.calibration import margins

GOOD = {"status": "answer", "value": "linux"}
NO = {"status": "missing"}


def frame():
    return json.loads(Path("examples/read.json").read_text())


def sample():
    return json.loads(Path("examples/read-menu.json").read_text())


class VerifiedReadTests(unittest.TestCase):
    def test_exhaustive_oracle(self):
        for case in cases(size=65):
            expect, *_ = reference(case)
            answer = checked_read(case.frame)
            self.assertEqual(None if answer["status"] == "defer" else answer, expect, case.name)

    def test_all_interpretations_with_two_conditions_and_repeated_ids(self):
        for first, second in itertools.product(range(6), repeat=2):
            rows = [
                dict(k="x" if i < 3 else "y", target=1, x=i % 2 == 0, y=i % 3 == 0)
                for i in (first, second)
            ]
            q = dict(select="k", where={"target": 1}, optional={"x": True, "y": True})
            results = [
                sorted({r["k"] for r in rows if (not x or r["x"]) and (not y or r["y"])})
                for x, y in itertools.product((True, False), repeat=2)
            ]
            for mode in ("count", "set", "one"):
                ans = checked_read(dict(complete=True, rows=rows, query=q | {"mode": mode}))
                if any(v != results[0] for v in results) or (mode == "one" and len(results[0]) > 1):
                    self.assertEqual(ans["status"], "defer")
                else:
                    expected = {"one": results[0][0], "count": len(results[0]), "set": results[0]}[
                        mode
                    ]
                    self.assertEqual(ans, {"status": "answer", "value": expected})

    def test_retry_and_ambiguity(self):
        f = frame()
        first = copy.deepcopy(f)
        for perm in itertools.permutations(f["rows"]):
            self.assertEqual(checked_read(f | {"rows": list(perm)}), GOOD)
        self.assertEqual(first, f)
        f["rows"][-1]["state"] = "passed"
        self.assertEqual(checked_read(f), dict(status="defer", reason="scope"))
        f["query"].pop("optional")
        self.assertEqual(checked_read(f), GOOD)
        f["rows"][0]["state"] = "failed"
        self.assertEqual(checked_read(f), dict(status="defer", reason="multiple"))
        f["query"]["mode"] = "set"
        self.assertEqual(checked_read(f)["value"], ["linux", "windows"])
        f["query"]["mode"] = "count"
        self.assertEqual(checked_read(f)["value"], 2)

    def test_unsupported_input_or_extra_elements_never_leak_records(self):
        f = frame()
        for change in [
            {"rows": []},
            {"rows": {}},
            {"rows": [0]},
            {"extra": "linux"},
            {"rows": [{"i": 1}] * 4097},
            {"rows": [{str(i): 0 for i in range(129)}]},
            {"query": None},
            {"complete": False},
            {"complete": 0},
            {"complete": 1},
            {"complete": "true"},
            {"complete": None},
            {"rows": [{"k": "x" * MAX_BYTES}]},
            {"rows": [{"k": float("nan")}]},
            {"rows": [{"k": MAX_INT + 1}]},
            {"rows": f["rows"] + [{"job": "linux", "state": "failed", "latest": 1}]},
        ]:
            ans = checked_read(f | change)
            self.assertEqual(set(ans), {"status", "reason"})
            self.assertEqual(ans["status"], "defer")
            self.assertNotIn("linux", str(ans))
        for key in f:
            self.assertEqual(
                checked_read({k: v for k, v in f.items() if k != key})["status"], "defer"
            )

    def test_modes_missing_and_typed_predicates(self):
        f = frame()
        f["query"]["where"]["state"] = "other"
        for mode, result in [
            ("one", NO),
            ("set", dict(status="answer", value=[])),
            ("count", dict(status="answer", value=0)),
        ]:
            f["query"]["mode"] = mode
            self.assertEqual(checked_read(f), result)
        for wrong in (1, 1.0, "true", None):
            f = frame()
            f["query"]["optional"]["latest"] = wrong
            self.assertEqual(checked_read(f)["status"], "defer")
        f = frame()
        for row in f["rows"]:
            row["job"] = -1
        self.assertEqual(checked_read(f)["value"], -1)
        f["rows"][0]["job"] = "-1"
        self.assertEqual(checked_read(f)["status"], "defer")

    def test_invalid_query(self):
        f = frame()
        for extra in (
            dict(mode="sum"),
            dict(mode=None),
            dict(select="no such column"),
            dict(select="x" * 65),
            dict(where={}),
            dict(where={"state": []}),
            dict(where={"state": "x" * 257}),
            dict(where={"state": "a\nb"}),
            dict(optional={"state": "failed"}),
            dict(optional={f"k{i}": 1 for i in range(33)}),
            dict(where={"state": b"abc"}),
            dict(where={"state": None}),
            dict(action="run"),
        ):
            self.assertEqual(checked_read(f | {"query": f["query"] | extra})["status"], "defer")

    def test_identifier_and_result_size_limits(self):
        f = frame()
        for value in (None, True, 1.0, 1 << 60, "", "a\nb", "!shell", "x" * 129, "→", "\ud800", {}):
            f["rows"][0]["job"] = value
            self.assertEqual(checked_read(f)["status"], "defer")
        q = dict(select="id", where={"ok": True}, mode="set")
        f = dict(complete=True, rows=[{"id": i, "ok": True} for i in range(129)], query=q)
        self.assertEqual(checked_read(f), dict(status="defer", reason="limit"))
        q["mode"] = "count"
        self.assertEqual(checked_read(f)["value"], 129)
        q["mode"] = "set"
        f["rows"].pop()
        self.assertEqual(checked_read(f)["value"], list(range(128)))

    def test_counterexamples_stay_visible(self):
        for name, original, truth in false_contracts():
            self.assertNotEqual(checked_read(original), truth, name)

    def test_menu_binding_and_no_mutation(self):
        data = sample()
        m = ReadMenu(data)
        self.assertEqual(m.resolve(["failed", "failed_latest"]), GOOD)
        self.assertEqual(m.resolve(["skipped"]), NO)
        self.assertEqual(m.resolve(["timeout"]), dict(status="defer", reason="scope"))
        self.assertEqual(m.resolve(["failed", "skipped"]), dict(status="defer", reason="intent"))
        for invalid in (None, [], "failed", ["failed", []], ["missing"], ["failed"] * 33):
            self.assertEqual(m.resolve(invalid)["status"], "defer")
        data["rows"].clear()
        m.resolve(["failed"])["value"] = "replaced"
        self.assertEqual(m.resolve(["failed"]), GOOD)
        incomplete = ReadMenu(sample() | {"complete": False})
        self.assertEqual(incomplete.resolve(["failed"]), dict(status="defer", reason="incomplete"))

    def test_multiple_shapes_and_unbound_questions(self):
        d = sample()
        first = d["queries"]["failed"]
        for qs in (
            {},
            {"?": first},
            {str(i): first for i in range(33)},
            {"a": first, "b": first | {"select": "state"}},
            {"a": first, "b": first | {"mode": "count"}},
        ):
            with self.assertRaises(ValueError):
                ReadMenu(d | {"queries": qs})

    def test_exact_upper_bound(self):
        self.assertIsNone(upper(0, 0))
        self.assertEqual(upper(1, 1), 1)
        self.assertAlmostEqual(upper(0, 100), 0.02951304960704)
        self.assertAlmostEqual(upper(1, 2), 0.95**0.5)
        self.assertAlmostEqual(upper(8, 9), 0.95 ** (1 / 9))
        self.assertLess(upper(0, 299), 0.01)
        self.assertGreater(upper(0, 298), 0.01)
        for args in ((-1, 0), (1, 0), (0, 1, 0), (1.0, 2)):
            with self.assertRaises(ValueError):
                upper(*args)


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        d = sample()
        d["queries"].pop("timeout")
        self.menu = ReadMenu(d)
        self.p = dict(failed=0.5, failed_latest=0.5, skipped=0.0, other=0.0)

    def fit(self, n=99):
        return CalibratedMenu.fit([(self.p, "failed")] * n, profile="v", reject="other")

    def test_exact_rank_ties_and_too_few_examples(self):
        fit = self.fit()
        self.assertEqual(fit.threshold, 0.0)
        self.assertEqual(fit.plausible(self.p, profile="v"), ("failed", "failed_latest"))
        self.assertEqual(fit.resolve(self.menu, self.p, profile="v"), GOOD)
        self.assertEqual(self.fit(98).threshold, 1)
        self.assertEqual(self.fit(98).resolve(self.menu, self.p, profile="v")["status"], "defer")
        ex = [(self.p, "failed")] * 495 + [(self.p, "other")] * 4
        self.assertEqual(CalibratedMenu.fit(ex, profile="v", reject="other").threshold, 0)
        self.assertEqual(CalibratedMenu.fit(ex[::-1], profile="v", reject="other").threshold, 0)

    def test_reject_empty_and_disagreement(self):
        fit = self.fit()
        for alt in ("skipped", "other"):
            values = self.p | {"failed_latest": 0.0, alt: 0.5}
            self.assertEqual(fit.resolve(self.menu, values, profile="v")["status"], "defer")
        strong = self.p | {"failed_latest": 0.0, "failed": 1.0}
        empty = CalibratedMenu.fit([(strong, "failed")] * 99, profile="v", reject="other")
        self.assertEqual(empty.plausible(self.p, profile="v"), ())
        self.assertEqual(empty.resolve(self.menu, self.p, profile="v")["status"], "defer")

    def test_probability_completeness_and_profile(self):
        fit = self.fit()
        self.assertEqual(fit.resolve(self.menu, self.p, profile="w")["reason"], "profile")
        self.assertEqual(fit.resolve(ReadMenu(sample()), self.p, profile="v")["reason"], "profile")
        for scores in (
            None,
            {},
            dict(a=1.0),
            dict(a=1.1, b=-0.1),
            dict(a=0.2, b=0.2),
            dict(a=True, b=False),
            dict(a=0.2, b=float("nan")),
            dict(a=1.0, b=float("inf")),
        ):
            with self.assertRaises(ValueError):
                margins(scores)
            self.assertEqual(fit.resolve(self.menu, scores, profile="v")["reason"], "profile")
        for data in (
            [],
            [(self.p, "unknown")],
            [(self.p, "other"), ({"other": 0.5, "a": 0.5}, "a")],
        ):
            with self.assertRaises(ValueError):
                CalibratedMenu.fit(data, profile="v", reject="other")
        for alpha in (0.0, 1.0, 0.01j, True, float("nan")):
            with self.assertRaises(ValueError):
                CalibratedMenu.fit([(self.p, "other")], profile="v", reject="other", alpha=alpha)
