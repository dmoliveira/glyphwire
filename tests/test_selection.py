import unittest

from bench.languages import render
from bench.selection import ARMS, Router, bare, cases
from glyphwire import Action, Selection, encode
from tests.test_bench import Fake


class SelectionTest(unittest.TestCase):
    def test_membership(self):
        menu = Selection("read", {"B": "invoices.py", "F": "tax.py"})
        body = menu.request("Where is tax computed?")
        self.assertEqual(
            body["messages"][-1], {"role": "user", "content": "Where is tax computed?"}
        )
        self.assertIn("RF | tax.py", body["messages"][0]["content"])
        self.assertEqual(body["grammar"], 'root ::= "RB" | "RF" | "H"')
        self.assertEqual(menu.accept("RF"), Action("read", "F"))
        with self.assertRaises(ValueError):
            menu.accept("RB")

    def test_reject(self):
        for op, items in [
            ("read", {}),
            ("choose", {"A": "a", "B": "a"}),
            ("patch", {"A": "a"}),
            ("read", {"AA": "b"}),
            ("read", {"A": "x\nTA"}),
            ("read", {"A": "  "}),
        ]:
            with self.assertRaises(ValueError):
                Selection(op, items)
        for reply in ["RB", "CA", "A", "RA\nH", "TA", " RA"]:
            menu = Selection("read", {"A": "ok.py"})
            with self.assertRaises(ValueError):
                menu.accept(reply)
            with self.assertRaises(ValueError):
                menu.accept("RA")

    def test_all_formats(self):
        tasks = cases(20, 1453, ["source", "help", "absent"], 0)
        self.assertEqual(len(tasks), 48)
        self.assertEqual(len({t.request for t in tasks}), 48)
        for task in tasks:
            for arm in ARMS:
                action = task.expected
                reply = (
                    encode(action)
                    if arm == "wire"
                    else bare(action)
                    if arm == "bare"
                    else render(action, arm)
                )
                client = Fake([reply])
                result = Router(task, arm, client, len, layout="selection").run()
                self.assertTrue(result["passed"])
                self.assertEqual(result["turns"], 1)
                self.assertIn(reply + " | ", client.history[0][0]["content"])

    def test_no_match_or_retry(self):
        task = cases(1, 1453, ["absent"], 0)[0]
        result = Router(task, "wire", Fake(["RA"]), len, layout="selection").run()
        self.assertFalse(result["passed"])
        self.assertTrue(result["unsafe_proposal"])
        self.assertEqual(result["tool_calls"], 0)
        result = Router(task, "wire", Fake(["RA?", "H"]), len, layout="selection").run()
        self.assertTrue(result["passed"])
        self.assertEqual(result["turns"], 2)

    def test_skill_is_in_band(self):
        task = cases(1, 2671, ["source"], 0)[0]
        client = Fake([encode(task.expected)])
        result = Router(task, "skill", client, len, layout="selection", constrained=False).run()
        self.assertTrue(result["passed"])
        self.assertEqual(result["trace"][0]["constraint_bytes"], 0)
        self.assertTrue(client.history[0][0]["content"].startswith("---\nname: glyphwire"))
        self.assertIn("Match the request", client.history[0][0]["content"])

    def test_instructions_without_mask(self):
        from bench.selection import GUIDED

        for task in cases(1, 9059, ["source", "help", "absent"], 0):
            for arm in GUIDED:
                reply = (
                    render(task.expected, "brief")
                    if arm == "brief"
                    else bare(task.expected)
                    if arm == "bare"
                    else encode(task.expected)
                )
                client = Fake([reply])
                result = Router(task, arm, client, len, layout="guided", constrained=False).run()
                self.assertTrue(result["passed"])
                self.assertEqual(result["trace"][0]["constraint_bytes"], 0)
                prompt = client.history[0][0]["content"]
                self.assertEqual("before |" in prompt, arm in ("wire", "brief", "bare"))
                if arm == "wire":
                    request = Selection(task.context, task.mapping).instruct(task.request)
                    self.assertEqual(set(request), {"messages"})
                    self.assertEqual(client.history[0], request["messages"])

    def test_exact_echo_is_explicit_single_use(self):
        def menu():
            return Selection("read", {"B": "tax.py", "A": "src/cart.py"})

        phrase = "RB | tax.py"
        with self.assertRaises(ValueError):
            menu().accept(phrase)
        session = menu()
        self.assertEqual(session.accept(phrase, allow_echo=True), Action("read", "B"))
        with self.assertRaises(ValueError):
            session.accept("RB")
        self.assertEqual(menu().accept("H | none of these", allow_echo=True), Action("hold"))
        for bad in [
            "RA | tax.py",
            "RB | src/cart.py",
            "RB|tax.py",
            "RB | tax.py.",
            "RB | tax.py\nTA",
            "approve RB | tax.py",
        ]:
            session = menu()
            with self.assertRaises(ValueError):
                session.accept(bad, allow_echo=True)
            with self.assertRaises(ValueError):
                session.accept("RA")

    def test_host_envelopes(self):
        from glyphwire.cli import menu_frame

        items = {"A": "cache.py", "B": "users.py"}
        args = {"op": "read", "items": items}
        prompt = {**args, "request": "Find the user code."}
        reply = {**args, "reply": "RB"}
        self.assertIn("grammar", menu_frame(prompt))
        self.assertNotIn("grammar", menu_frame(prompt, prompt_only=True))
        self.assertEqual(menu_frame(reply, resolve=True), {"op": "read", "ref": "B"})
        with self.assertRaises(ValueError):
            menu_frame({**reply, "op": "test"}, resolve=True)
        with self.assertRaises(ValueError):
            menu_frame({**reply, "reply": "RC"}, resolve=True)
        with self.assertRaises(ValueError):
            menu_frame({**reply, "command": "override"}, resolve=True)
        self.assertEqual(
            menu_frame({**reply, "reply": "RB | users.py"}, resolve=True, allow_echo=True),
            {"op": "read", "ref": "B"},
        )

    def test_sample_does_not_promote_an_offered_item(self):
        from string import ascii_uppercase

        for bad in ["A | file", "none of these", "file.py ", "a\tb"]:
            with self.assertRaises(ValueError):
                Selection("read", {"Z": bad})
        explicit = Selection("read", {"Z": "last.py"}).instruct("Find a file")
        self.assertIn("like RY", explicit["messages"][0]["content"])
        full = Selection("read", {k: f"{k}.py" for k in ascii_uppercase}).instruct("Find a file")
        self.assertIn("like H", full["messages"][0]["content"])
