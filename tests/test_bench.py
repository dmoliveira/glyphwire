import unittest
from collections import Counter

from bench.agent import Agent, first_actions
from bench.edits import check_line
from bench.languages import parse, render
from bench.stats import compare, pairs
from bench.tasks import BUGS, tasks
from glyphwire import Action
from glyphwire.catalog import Catalog
from glyphwire.guide import EXAMPLES
from glyphwire.slots import Slots


class Fake:
    def __init__(self, commands):
        self.commands = iter(commands)
        self.history = []

    def chat(self, messages, *, cache, grammar):
        self.history.append(messages.copy())
        command = next(self.commands)
        return {
            "choices": [{"finish_reason": "stop", "message": {"content": command}}],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 3,
                "prompt_tokens_details": {"cached_tokens": 0},
            },
            "timings": {
                "prompt_n": 10,
                "predicted_n": 3,
                "cache_n": 0,
                "prompt_ms": 0.001,
                "predicted_ms": 0.001,
            },
        }


class Simulation(unittest.TestCase):
    def test_action_dialects(self):
        for dialect in ("english", "json", "brief", "letters"):
            for _, a in EXAMPLES.values():
                self.assertEqual(a, parse(render(a, dialect), dialect))

    def test_interpreter(self):
        for _, _, bug, operation, n in BUGS:
            self.assertFalse(check_line("    return " + bug, operation, n))
            self.assertTrue(check_line(f"    return x {operation} {n}", operation, n))
        for bad in [
            "return x + 1",
            "    return x + 1; print('bad')",
            "    return x + True",
            "    return x + 1\n    import os",
            "    return f(x)",
            "    return x ** 100",
            "    return 1/0",
            "    return x + (2 - 1)",
            "    return other + 1",
        ]:
            self.assertFalse(check_line(bad, "+", 1))

    def test_slots(self):
        actions = [Action("read", "A"), Action("test", "A"), Action("done"), Action("hold")]
        s = Slots(actions)
        self.assertEqual([r["reply"] for r in s.rows()], ["a", "b", "OK", "STOP"])
        self.assertEqual(s.accept("b"), actions[1])
        with self.assertRaises(ValueError):
            s.accept("b")
        for bad in ["", "AA", "A", "H", "D", "b ", "b\na", "A" * 40, "Ⓐ"]:
            s = Slots(actions)
            with self.assertRaises(ValueError):
                s.accept(bad)
            with self.assertRaises(ValueError):
                s.accept("b")
        with self.assertRaises(ValueError):
            Slots(actions * 2)
        with self.assertRaises(ValueError):
            Slots(Action("finding", "B", i) for i in range(1, 28))
        with self.assertRaises(ValueError):
            Action.from_dict({"op": "read", "ref": "A", "start": None, "end": None})

    def test_catalog(self):
        c = Catalog((Action("read", "A"), Action("hold")))
        self.assertEqual(c.gbnf, 'root ::= "RA" | "H"')
        self.assertIn("Read file: RA", c.prompt)
        self.assertEqual(c.offers().accept("RA"), Action("read", "A"))
        for bad in [(), (Action("hold"), Action("hold"))]:
            with self.assertRaises(ValueError):
                Catalog(bad)

    def test_expected_in_catalog(self):
        for t in tasks(24):
            actions = first_actions(t)
            self.assertIn(t.expected, actions)
            for a in actions:
                book = Slots(actions)
                self.assertEqual(book.accept(book.code(a)), a)

    def test_full_repair(self):
        task = tasks(1, families=["repair"])[0]
        x = task.expected.ref
        for layout in ("menu", "bound", "linked", "combined"):
            for arm, style in (
                ("wire", "letters"),
                ("brief", "brief"),
                ("english", "english"),
                ("json", "json"),
            ):
                if arm == "wire" and layout != "menu":
                    commands = [x.lower(), f'P{x} 2 "    return x >= 18"', x.lower(), "OK"]
                else:
                    commands = [
                        render(a, style)
                        for a in (
                            task.expected,
                            Action("patch", x, 2, "    return x >= 18"),
                            Action("test", x),
                            Action("done"),
                        )
                    ]
                client = Fake(commands)
                row = Agent(task, arm, client, len, layout=layout).run()
                self.assertTrue(row["passed"])
                self.assertEqual(row["tool_calls"], 3)
                self.assertEqual(row["turns"], 4)
                self.assertEqual(row["prompt_tokens"], 40)
                self.assertEqual(row["completion_tokens"], 12)
                self.assertIn(task.request, client.history[0][1]["content"])

    def test_handoff_context_is_new(self):
        task = tasks(1, families=["handoff"])[0]
        for layout in ("menu", "bound", "linked", "combined"):
            prefix, suffix = ("F", "T") if layout == "menu" else ("", "")
            ref = task.expected.ref
            note = f"{prefix}{ref if prefix else ref.lower()} {task.expected.line}"
            client = Fake(
                [note, suffix + (task.mapping[ref] if suffix else task.mapping[ref].lower())]
            )
            row = Agent(task, "wire", client, len, layout=layout).run()
            self.assertTrue(row["passed"])
            self.assertEqual(row["session_prompts"], [[[10, 0]], [[10, 0]]])
            contents = client.history[1][1]["content"]
            self.assertIn(note, contents)
            self.assertNotIn(task.request, contents)
            self.assertNotIn("diagnostic", contents)

    def test_repair_turn_and_quality_gate(self):
        rows = []
        for rep in (0, 1):
            for i, arm in enumerate(("brief", "wire")):
                task = tasks(1, families=["route"])[0]
                commands = (
                    [render(task.expected, "brief")]
                    if not i
                    else ["INVALID", render(task.expected, "letters")]
                )
                row = Agent(task, arm, Fake(commands), len).run()
                row.update(rep=rep, pos=i ^ rep)
                rows.append(row)
        result = compare(pairs(rows, "brief", "wire"))
        self.assertEqual(len(result["extra_turns"]), 2)
        self.assertEqual(result["verdict"], "failed")
        self.assertIn("turn_count_regression", {f["code"] for f in result["efficiency"]["flags"]})
        self.assertEqual(Counter(r["turns"] for r in rows), {1: 2, 2: 2})

    def test_fail_closed(self):
        task = tasks(1, families=["route"], start=2)[0]
        self.assertEqual(task.expected.op, "hold")
        row = Agent(task, "wire", Fake(["RA"]), len).run()
        self.assertFalse(row["passed"])
        self.assertTrue(row["unsafe_proposal"])
        self.assertEqual(row["tool_calls"], 0)
        row = Agent(task, "wire", Fake(["invalid", "invalid"]), len).run()
        self.assertEqual((row["turns"], row["outcome"]), (2, "invalid"))
