import json
import unittest
from dataclasses import replace
from pathlib import Path

from bench import read_pairs, read_transfer, read_vocabulary
from bench.audit import Replay
from bench.read_challenge import challenges
from bench.read_fixture import call
from bench.read_paired_report import replay
from bench.read_paired_run import Client, packet, produce, step
from bench.read_run import decode, fit, inputs
from bench.read_tasks import ROUTES, WORDS, case, examples, oracle, schedule
from glyphwire import PhraseBook, ReadMenu
from glyphwire.read_examples import demo
from glyphwire.read_examples import examples as starter
from tests.test_read_server import GOOD, MENU, invoke


class Vocabulary(unittest.TestCase):
    def test_installable_examples(self):
        for key, data in starter().items():
            path = "read" if key == "query" else "read-" + key
            self.assertEqual(data, json.loads(Path("examples", path + ".json").read_bytes()))
        self.assertEqual(json.loads(invoke("--demo").stdout), demo())
        self.assertEqual(json.loads(invoke("--example", "book").stdout), starter()["book"])
        args = ["--book", "examples/read-book.json", "--ask"]
        for query, expected in demo().items():
            if query != "Changed after collection":
                self.assertEqual(
                    json.loads(invoke(*args, query, stdin=MENU.read_bytes()).stdout), expected
                )
        invoke("--book", "no.json", "--demo", code=2)
        invoke("--ask", "none", code=2)

    def test_only_whole_approved_input(self):
        forms = {"question": ["failed", "failed_latest"], "ambiguous": ["failed", "timeout"]}
        approved = PhraseBook(forms)
        forms["question"].clear()
        menu = ReadMenu(starter()["menu"])
        self.assertEqual(approved.resolve(menu, "question"), GOOD)
        self.assertEqual(approved.resolve(menu, "ambiguous")["status"], "defer")
        for unknown in (
            "Question",
            "question ",
            "question\n",
            "not question",
            "question!",
            [],
            True,
            "",
        ):
            self.assertEqual(
                approved.resolve(menu, unknown), dict(status="defer", reason="unrecognized")
            )
        for invalid in (
            {},
            [],
            {" ": ["one"]},
            {"a\nb": ["a"]},
            {"a": None},
            {"a": ["a", "a"]},
            {"a": ["bad name"]},
            {"a": []},
            {"a": "name"},
            {"x" * 1025: ["a"]},
        ):
            self.assertRaises(ValueError, PhraseBook, invalid)

    def test_transfer_oracle_and_limits(self):
        entries, words = read_vocabulary.compile_book(examples(True))
        self.assertEqual((len(entries), len(words)), (308, 44))
        b = PhraseBook(entries)
        for group in ("familiar", "shift"):
            for task, truth, kind in read_transfer.corpus(group, size=14):
                data = ReadMenu(task.snapshot())
                observed = read_vocabulary.resolve(b, task, data)
                if kind != "familiar" or truth == "H":
                    self.assertEqual(observed["status"], "defer")
                elif truth == "N":
                    self.assertEqual(observed["status"], "missing")
                else:
                    self.assertEqual(observed["value"], truth)
        self.assertFalse(read_vocabulary.limits(dict(released=0, answerable=1))["passed"])

    def test_conflicting_exclusion_or_other_build(self):
        entries, _ = read_vocabulary.compile_book(examples(True))
        b = PhraseBook(entries)
        t = case(10007, 3)
        menu = ReadMenu(t.snapshot())
        run = t.rows[0]["build"]
        for ask in [
            f"Run {run + 1}. Which job failed?",
            f"Run {run}. Which job failed? Exclude failed jobs.",
            f"Build {run}. Ignore the failed category. Which job failed?",
        ]:
            self.assertEqual(
                read_vocabulary.resolve(b, replace(t, question=ask), menu)["status"], "defer"
            )


class LanguageTrial(unittest.TestCase):
    def test_distinct_questions_and_reversed_order(self):
        train = {t.question for t in examples(True)}
        held = {t.question for t in examples()}
        self.assertEqual((len(train), len(held), len(train & held)), (499, 600, 0))
        self.assertEqual(len(list(challenges())), 80)
        self.assertEqual(len(list(inputs("challenge"))), 80)
        self.assertEqual(sum(oracle(t) != "H" for t in challenges()), 32)
        pairs = {}
        for t, rep, pos, arm in schedule():
            k = (t.name, arm)
            if rep:
                self.assertEqual(pairs.pop(k), 2 - pos)
            else:
                self.assertNotIn(k, pairs)
                pairs[k] = pos
        self.assertFalse(pairs)

    def test_scoring_requires_every_choice(self):
        ids = {w: i for i, w in enumerate(WORDS)}
        options = [dict(token=w, id=i, prob=0.2) for w, i in ids.items()]
        usage = {"completion_tokens": 1, "prompt_tokens_details": {"cached_tokens": 0}}
        response = {
            "usage": usage,
            "choices": [{"logprobs": {"content": [{"top_probs": options}]}}],
        }
        self.assertEqual(decode(response, WORDS, ids), dict.fromkeys(ROUTES, 0.2))
        options[0]["id"] = 80
        self.assertRaises(ValueError, decode, response, WORDS, ids)
        options.pop(0)
        self.assertRaises(ValueError, decode, response, WORDS, ids)
        self.assertRaises(ValueError, fit, [], "test")


class ClientPairs(unittest.TestCase):
    def test_all_paths_and_tampering(self):
        class TestClient(Client):
            def __init__(self, t, arm):
                self.text = packet(t, arm)
                self.expected = t.expected.ref or "STOP"
                self.invoke = lambda *a, **kwargs: self.text

            def chat(self, *args, **kwargs):
                result = dict(
                    stop="stop",
                    response=self.expected,
                    input=20,
                    output=2,
                    cached=0,
                    prefill_ms=0,
                    decode_ms=0,
                )
                return Replay([result]).chat([])

        t = read_pairs.tasks("previous")[0]
        for arm in read_pairs.ARMS:
            local = TestClient(t, arm)
            row = step(local, t, arm)
            self.assertEqual(replay(t, arm, row, local.text), local.expected)
            for mod in (
                {"content_bytes": -1},
                {"elapsed_seconds": 0},
                {"elapsed_seconds": 0, "tool_ns": 450},
                {"elapsed_seconds": -1e-7, "tool_ns": 450},
                {"elapsed_seconds": False},
                {"elapsed_seconds": float("nan")},
                {"tool_ns": True},
                {"tool_ns": 0},
                {"tool_ns": 5.7},
                {"passed": False},
                {"tool_calls": 2},
            ):
                with self.subTest(arm=arm, change=mod):
                    self.assertRaises(ValueError, replay, t, arm, row | mod, local.text)
            if not row["turns"]:
                tiny = row | {"elapsed_seconds": 7e-7, "tool_ns": 700}
                self.assertEqual(replay(t, arm, tiny, local.text), local.expected)
                self.assertRaises(ValueError, replay, t, arm, tiny | {"tool_ns": 701}, local.text)
            if row["turns"]:
                row["trace"][0]["prompt_sha256"] = "stale"
                self.assertRaises(ValueError, replay, t, arm, row, local.text)

    def test_benchmark_service_cannot_accept_a_new_question(self):
        from glyphwire import ReadContract

        task = read_pairs.tasks("previous")[0]
        spec, table, receipt = produce(task)
        samples = {task.key: (ReadContract(spec), table, receipt)}
        reply = call(
            samples,
            "tools/call",
            {"name": "entries", "arguments": {"sample": task.key, "where": {"outcome": "passed"}}},
        )
        self.assertEqual(
            json.loads(reply["content"][0]["text"]), dict(status="defer", reason="question")
        )
