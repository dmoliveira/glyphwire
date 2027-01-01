import unittest
from collections import Counter
from unittest.mock import Mock

from bench.contracts.hint import attach
from bench.contracts.projects import TASKS
from bench.contracts.report import additional, analyze, replay
from bench.contracts.study import ARMS, MODELS, collect, schedule
from bench.contracts.workspace import Project, check, contract
from glyphwire._json import dump, load


class Contracts(unittest.TestCase):
    def test_balance(self):
        plans = list(schedule())
        self.assertEqual(len(plans), 48)
        self.assertEqual(len({(p["model"], p["arm"], p["task"]) for p in plans}), 48)
        for model in MODELS:
            for arm in ARMS:
                group = [
                    TASKS[p["task"]]
                    for p in plans
                    if p["model"] == model and p["arm"] == arm and p["pos"] == 0
                ]
                self.assertEqual(
                    Counter((t.language, t.local) for t in group),
                    {
                        (lang, local): 1 if local else 2
                        for lang in ("python", "typescript")
                        for local in (True, False)
                    },
                )
        for task in TASKS:
            self.assertEqual(
                {p["arm"] for p in plans if p["task"] == task and p["pos"] == 0}, set(ARMS)
            )

    def test_cases(self):
        for name, t in TASKS.items():
            for hidden in (False, True):
                self.assertIn("failures", check(t, t.broken, hidden), name)
                self.assertFalse(check(t, t.reference, hidden))
                for row, _ in t.fixture(hidden):
                    self.assertTrue(all(3 <= v <= 29 for v in row.values()))
            self.assertTrue(additional(t, t.reference))
            self.assertFalse(additional(t, t.broken))

    def test_only_supported_external_declarations(self):
        for name, t in TASKS.items():
            a, b = [Project(name, k) for k in ARMS]
            original = load(a.call("run_tests", {}))
            candidate = load(b.call("run_tests", {}))
            self.assertEqual(attach(original, a.files), candidate)
            self.assertEqual("declaration" in candidate, not t.local)
            self.assertFalse(b.read)
            if not t.local:
                hint = candidate.pop("declaration")
                self.assertEqual(hint, contract(a.files, a.target))
                self.assertNotIn("return ", hint)
            self.assertEqual(dump(original), dump(candidate))
            for w in (a, b):
                w.call("write_expression", dict(path=w.target, expression=t.reference))
                self.assertEqual(load(w.call("run_tests", {})), {"passed": 6})

    def test_filter_fallback(self):
        a = Project("rewards", "paths")
        result = load(a.call("run_tests", {}))
        key = "lib/credit.py"
        for bad in (
            "",
            "@decorate\n" + a.files[key],
            a.files[key] * 2,
            "invalid",
            a.files[key].replace("= 0", '= "private"'),
            a.files[key].replace("= 0", "= 99"),
            a.files[key].replace("= 0", "= lookup()"),
            "x" * 9000,
        ):
            self.assertEqual(attach(result, a.files | {key: bad}), result)
        self.assertEqual(attach(result, {a.target: a.files[a.target]}), result)
        self.assertEqual(
            attach(result, a.files | {a.target: a.files[a.target] + "credit = other\n"}), result
        )
        for packet in (
            {"passed": 6},
            result | dict(declaration="other"),
            result | dict(path="../x.py"),
        ):
            self.assertEqual(attach(packet, a.files), packet)
        b = Project("payout", "paths")
        packet = load(b.call("run_tests", {}))
        self.assertEqual(
            attach(packet, b.files | {"lib/types.ts": "export type Payout = unknown;"}), packet
        )

    def test_only_bounded_expressions(self):
        for name, cases in (
            ("payout", ["row.other", "row['x']", "row.x()", "row.a + row.b + row.c"]),
            (
                "invoice",
                [
                    "charge(*quantity)",
                    "charge(price=0)",
                    "other(quantity)",
                    "charge(quantity,rate_cents=unit_price + 1)",
                    "charge(quantity, **coupon)",
                ],
            ),
        ):
            for expr in cases:
                self.assertIn("error", check(TASKS[name], expr, False))
            w = Project(name, "auto")
            self.assertNotEqual(
                w.call("write_expression", dict(path=w.target, expression="x" * 301)), "Saved"
            )
            self.assertNotEqual(
                w.call("write_expression", dict(path="lib/types.ts", expression="a")), "Saved"
            )
            self.assertFalse(w.writes)

    def row(self, plan):
        w = Project(plan["task"], plan["arm"])
        retry = plan["task"] == "payout" and plan["arm"] == "paths"

        def run(model, prompt, tools, base, dev, respond, max_calls):
            respond("run_tests", {})
            respond("read_file", dict(path=w.target))
            if retry:
                respond("write_expression", dict(path=w.target, expression="row.fee"))
                respond("run_tests", {})
            respond("write_expression", dict(path=w.target, expression=w.task.reference))
            respond("run_tests", {})
            n = 6 if retry else 4
            return dict(steps=[[50, 0]] * (n + 1), output=20, calls=n, seconds=n, reply="Done")

        return collect(Mock(session=run), plan)

    def test_replay_and_extra_cases(self):
        rows = [self.row(p) for p in schedule()]
        raw = "\n".join(map(dump, rows)).encode()
        summary, _ = analyze(raw)
        for result in summary["groups"]["external"]["models"].values():
            self.assertEqual(result["first_wins"], ["payout"])
            self.assertFalse(result["gate"])
        self.assertEqual(summary["additional"]["final_passed"], 48)
        self.assertEqual(summary["additional"]["disagreements"], [])
        self.assertEqual(summary["groups"]["local"]["totals"]["auto"]["hints"], 0)
        with self.assertRaises(ValueError):
            analyze(dump(rows[0]).encode())
        rows[0]["actions"][0]["result"] = "wrong"
        with self.assertRaises(ValueError):
            replay(rows[0])
