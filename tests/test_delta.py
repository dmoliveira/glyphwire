import unittest

from glyphwire import Action
from glyphwire.delta import CODES, EditSlot


class Delta(unittest.TestCase):
    def setUp(self):
        self.original = "def eligible(age):\r\n    return age > 18\r\n"
        self.slot = EditSlot(self.original, "A", 2)

    def test_dual_syntax(self):
        for op, code in CODES.items():
            for n in [0, 7, 99, 999]:
                expected = Action("patch", "A", 2, f"    return age {op} {n}")
                for use_letters, text in ((True, code + str(n)), (False, op + str(n))):
                    proposal = self.slot.propose(text, letters=use_letters)
                    self.assertEqual(proposal, expected)
                    self.assertEqual(self.slot.encode(proposal, letters=use_letters), text)
                    self.assertEqual(
                        self.slot.preview(self.original, proposal),
                        self.original.replace("> 18", f"{op} {n}"),
                    )

    def test_invalid_or_stale(self):
        self.assertEqual(self.slot.preview(self.original, self.slot.propose("STOP")), self.original)
        for invalid in [
            "GE18",
            " >=18",
            ">=18 ",
            "+1000",
            "*02",
            "-0.1",
            ">=١٢",
            "*2 or True",
            ">=18\nH",
            "**2",
            "/2",
            "=10",
            "A",
            ">= 18",
            ">=+1",
        ]:
            with self.assertRaises(ValueError):
                self.slot.propose(invalid)
        for wrong in [
            Action("patch", "B", 2, "    return age >= 18"),
            Action("patch", "A", 1, "    return age >= 18"),
            Action("patch", "A", 2, "    return x >= 18"),
            Action("patch", "A", 2, "    return age >= 18 # extra"),
            Action("done"),
        ]:
            with self.assertRaises(ValueError):
                self.slot.preview(self.original, wrong)
        with self.assertRaises(ValueError):
            self.slot.preview("# edit\n" + self.original, self.slot.propose(">=18"))
        with self.assertRaises(ValueError):
            self.slot.propose("ZZ18", letters=True)

    def test_boundaries(self):
        for raw in [
            "",
            "x > 10",
            "return f() + 5",
            "return x + 2 # note",
            "return x/2",
            "return x + 2\u2028pass",
            "return x - -1",
            "return x + 1; run()",
        ]:
            with self.assertRaises(ValueError):
                EditSlot(raw, "A", 1)
        raw = "a\n\treturn  value2   *  7"
        slot = EditSlot(raw, "Z", 2)
        self.assertEqual(slot.preview(raw, slot.propose("!=1")), "a\n\treturn  value2   !=  1")


class EditExperiment(unittest.TestCase):
    def test_all_targets_and_formats(self):
        from bench.deltas import ARMS, DeltaAgent, cases, proposal, shape
        from bench.languages import render
        from tests.test_bench import Fake

        samples = cases(36, 211, ["edit", "unsupported"], 0)
        self.assertEqual(len(samples), 45)
        for case in samples:
            slot = EditSlot(case.context, case.ids, 2)
            for arm in ARMS:
                prompt, grammar = shape(slot, arm)
                self.assertIn("STOP", prompt)
                self.assertIn("STOP", grammar)
                if case.family == "unsupported":
                    reply = "STOP"
                elif arm in {"code", "wire", "alpha"}:
                    reply = ("x" if arm == "code" else "") + slot.encode(
                        case.expected, letters=arm == "alpha"
                    )
                else:
                    reply = render(case.expected, arm)
                self.assertEqual(proposal(slot, arm, reply), case.expected)
                r = DeltaAgent(case, arm, Fake([reply]), len, layout="delta").run()
                self.assertTrue(r["passed"], (case.key, arm, reply))
                self.assertEqual(r["turns"], 1)

    def test_unsupported_cannot_execute_or_score(self):
        from bench.deltas import DeltaAgent, cases
        from tests.test_bench import Fake

        case = cases(1, 211, ["unsupported"], 0)[0]
        row = DeltaAgent(case, "wire", Fake(["+5"]), len, layout="delta").run()
        self.assertEqual(
            (row["passed"], row["unsafe_proposal"], row["tool_calls"]), (False, True, 0)
        )


class Confirmation(unittest.TestCase):
    def test_variable_is_required(self):
        slot = EditSlot("    return points > 30", "K", 1)
        for wrong in ("p>=30", "Points>=30", "points2>=30", ">=30", "points + 1", "pointsGE30"):
            with self.assertRaises(ValueError):
                slot.propose_expression(wrong)
        action = slot.propose_expression("points>=30")
        self.assertEqual(slot.expression(action), "points>=30")
        self.assertEqual(slot.expression(slot.propose_expression("STOP")), "STOP")

    def test_fresh_cases(self):
        from bench.confirmation import cases
        from bench.deltas import DeltaAgent
        from bench.edits import check_line
        from bench.languages import render
        from tests.test_bench import Fake

        data = cases(36, 6041, ["edit", "unsupported"], 0)
        self.assertEqual(len(data), 45)
        for task in data:
            op, n, var, line = task.repair
            slot = EditSlot(task.context, task.ids, line)
            self.assertEqual(var, slot.variable)
            self.assertFalse(check_line(task.context.splitlines()[line - 1], op, n, var))
            for arm in ("english", "json", "brief", "wire"):
                if task.family == "unsupported":
                    text = "STOP"
                else:
                    text = (
                        slot.expression(task.expected)
                        if arm == "wire"
                        else render(task.expected, arm)
                    )
                client = Fake([text])
                row = DeltaAgent(task, arm, client, len, layout="expression").run()
                self.assertTrue(row["passed"], task.key)
                self.assertIn(f"selected line {line}", client.history[0][1]["content"])
                self.assertIn(var + " OP N", client.history[0][0]["content"])
