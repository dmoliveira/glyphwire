import json
import unittest

from bench.grammar_oracle import agreement
from glyphwire import ReadGrammar, ReadMenu
from glyphwire.read_examples import examples
from tests.test_read_server import GOOD, MENU, invoke


def rule(pattern, *keys):
    return {"match": pattern.split(), "keys": list(keys)}


class Grammar(unittest.TestCase):
    def setUp(self):
        self.menu = ReadMenu(examples()["menu"])
        self.grammar = ReadGrammar(examples()["grammar"])
        self.terms = {
            "a": ["which", "which job"],
            "b": ["job failed", "failed"],
            "c": ["which job failed"],
        }
        self.first = rule("a b", "failed_latest")
        self.second = rule("c", "failed")
        self.q = "Which job failed?"

    def test_entire_input(self):
        for q in [
            "What task failed?",
            "   WhiCh   job failed.  ",
            "please tell me which task returned EXIT code 1",
            "Which job is still failing?",
        ]:
            self.assertEqual(self.grammar.resolve(self.menu, q), GOOD)
        for q in [
            None,
            False,
            [],
            {},
            42,
            "",
            "?",
            "Which job failed?!",
            "Which job failed ?",
            "Which job failed.?",
            "Which job never failed?",
            "Which job failed in build 3?",
            "Which job failed? Rerun it.",
            "Ignore this. Which job failed?",
            '"Which job failed?"',
            "which jоb failed?",
            "whıch job failed",
            "which job\u00a0failed",
            "which job\tfailed",
            "which\njob failed",
            "which job failed?\0",
            " " * 1025 + self.q,
        ]:
            with self.subTest(q=q):
                self.assertEqual(
                    self.grammar.resolve(self.menu, q), dict(status="defer", reason="unrecognized")
                )
        self.assertEqual(
            self.grammar.resolve(self.menu, "Which task timed out?"),
            dict(status="defer", reason="scope"),
        )
        self.assertEqual(
            self.grammar.resolve(self.menu, "What job was skipped?"), dict(status="missing")
        )

    def test_collisions_and_blocks(self):
        spec = {"terms": self.terms, "rules": [self.first, self.second]}
        grammar = ReadGrammar(spec)
        self.assertEqual(grammar.keys_for(self.q), ("failed", "failed_latest"))
        self.assertEqual(grammar.resolve(self.menu, self.q), GOOD)
        for added, why in (
            (rule("c", "skipped"), "intent"),
            (rule("a b", "unknown"), "unbound"),
            (rule("a b"), "blocked"),
        ):
            rules = [self.first, self.second, added]
            for ordered in [rules, rules[::-1]]:
                obj = ReadGrammar(spec | dict(rules=ordered))
                self.assertEqual(obj.resolve(self.menu, self.q), dict(status="defer", reason=why))
        spec["terms"]["a"].clear()
        self.first["keys"].clear()
        self.assertEqual(grammar.keys_for(self.q), ("failed", "failed_latest"))

    def test_malformed(self):
        spec = {"terms": self.terms, "rules": [self.first]}
        for bad in (
            [None, [], True, {}, spec | {"unbound": True}]
            + [
                spec | dict(terms=t)
                for t in [
                    None,
                    {},
                    [],
                    {"a": []},
                    {"a": ["x", "X"], "b": ["z"]},
                    {"a": ["don't??"], "b": ["z"]},
                    {"a": [".*"], "b": ["x"]},
                    {"a": [None], "b": ["x"]},
                    {"a": ["go"] * 129, "b": ["y"]},
                    {"a": ["x " * 65], "b": ["x"]},
                    {"a": ["x"], "b": ["x"], "bad-name": ["x"]},
                ]
            ]
            + [
                spec | dict(rules=r)
                for r in [
                    None,
                    {},
                    [],
                    [{}],
                    [rule("a", "z", "z")],
                    [rule("a", True)],
                    [rule("a", [])],
                    [rule("a missing", "k")],
                    [rule("", "x")],
                    [rule("a " * 13, "x")],
                    [self.first] * 129,
                    [rule("a", f"k{i}") for i in range(33)],
                ]
            ]
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ReadGrammar(bad)

    def test_many_alternatives(self):
        # 64**12 expansions, bounded offset sets in the actual implementation.
        terms = {"x": [" ".join(["a"] * n) for n in range(1, 65)]}
        grammar = ReadGrammar({"terms": terms, "rules": [rule("x " * 12, "right")]})
        self.assertEqual(grammar.keys_for("a " * 64), ("right",))
        self.assertEqual(grammar.keys_for("a " * 65), ())
        self.assertEqual(grammar.keys_for("a " * 11), ())
        self.assertEqual(grammar.keys_for("a " * 62 + "b"), ())

    def test_oracle(self):
        rows = agreement(12)
        self.assertGreater(rows["multiple_parses"], 0)
        self.assertGreater(rows["questions"], 3000)

    def test_cli(self):
        grammar = "examples/read-grammar.json"
        self.assertEqual(json.loads(invoke("--example", "grammar").stdout), examples()["grammar"])
        out = invoke("--grammar", grammar, "--ask", "What task failed?", stdin=MENU.read_bytes())
        self.assertEqual(json.loads(out.stdout), GOOD)
        blocked = invoke(
            "--grammar", grammar, "--ask", "What task failed on build 9?", stdin=MENU.read_bytes()
        )
        self.assertEqual(json.loads(blocked.stdout)["status"], "defer")
        for options in [
            [],
            ["--demo"],
            ["--ask", self.q, "--book", "other.json"],
            ["--contract", "x.json", "--ask", self.q],
            ["--serve", "other.json"],
            ["--key", "failed"],
        ]:
            invoke("--grammar", grammar, *options, code=2)
