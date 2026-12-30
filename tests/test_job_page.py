import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire import ReadReply
from glyphwire._json import dump
from glyphwire.config import HOSTS, render
from glyphwire.job_page import answer, make_binding
from glyphwire.read_examples import examples
from glyphwire.read_server import bind_files, bound_read
from tests.test_binding import exchange
from tests.test_read_server import invoke

DIRECT = ("--actions", "63", "2", "--ask")
QUESTION = "Which job failed?"
GOOD = {"status": "answer", "value": 502}


class Jobs(unittest.TestCase):
    def setUp(self):
        data = examples()
        self.page = data["jobs"]
        self.binding = data["jobs-binding"]
        self.raw = dump(self.page).encode()

    def test_trusted_source(self):
        for query, want in (
            (QUESTION, GOOD),
            ("Which job was skipped?", {"status": "missing"}),
            ("How many jobs timed out?", {"status": "answer", "value": 0}),
            ("How many jobs succeeded?", {"status": "answer", "value": 1}),
        ):
            direct = invoke(*DIRECT, query, stdin=self.raw)
            self.assertEqual(json.loads(direct.stdout), want)
            result = invoke(*DIRECT, query, "--make-binding", stdin=self.raw)
            binding = json.loads(result.stdout)
            self.assertEqual(bound_read(self.page, binding), want)
            self.assertEqual(binding, make_binding(63, 2, self.page, query))
            self.assertNotIn("conclusion", binding["actions"])
        self.assertEqual(json.loads(invoke("--example", "jobs").stdout), self.page)
        self.assertEqual(json.loads(invoke("--example", "jobs-binding").stdout), self.binding)

    def test_ambiguous_or_out_of_scope(self):
        a, b = self.page["jobs"]
        for data, q in (
            (self.page, QUESTION + " Rerun it."),
            (self.page, "How many jobs failed on another run?"),
            (self.page, "Which job failed?\n"),
            (self.page | {"jobs": [a, b | {"conclusion": "success"}]}, "Which job passed?"),
            (self.page | {"jobs": [], "total_count": 0}, QUESTION),
            (self.page | {"total_count": 1}, QUESTION),
            (self.page | {"jobs": [a, b | {"run_attempt": 1}]}, QUESTION),
        ):
            raw = dump(data).encode()
            self.assertEqual(json.loads(invoke(*DIRECT, q, stdin=raw).stdout)["status"], "defer")
            self.assertFalse(invoke(*DIRECT, q, "--make-binding", stdin=raw, code=2).stdout)
        broken = b'{"jobs":[],"total_count":1,"total_count":0}'
        invoke(*DIRECT, QUESTION, stdin=broken, code=2)

    def test_producer_reference(self):
        a, b = self.page["jobs"]
        self.assertEqual(bound_read(self.page | {"jobs": [b, a]}, self.binding), GOOD)
        for changed in [
            self.page | {"jobs": [a], "total_count": 1},
            self.page | {"jobs": [b], "total_count": 1},
            self.page | {"jobs": [a, b | {"id": 503}]},
            self.page | {"jobs": [a, b | {"conclusion": "skipped"}]},
            self.page | {"jobs": [a, b | {"status": "in_progress"}]},
            self.page | {"jobs": [a, b | {"run_id": 64}]},
            self.page | {"jobs": [a, b | {"run_attempt": True}]},
            self.page | {"jobs": [a, a]},
        ]:
            self.assertEqual(bound_read(changed, self.binding)["status"], "defer")
        for question in ["Which job was canceled?", "How many jobs failed?", "Rerun it"]:
            self.assertEqual(
                bound_read(self.page, self.binding | dict(question=question))["status"], "defer"
            )
        config = self.binding["actions"]
        for bad in (
            None,
            {},
            config | {"run": False},
            config | {"other": 1},
            config | {"expected": [501, 501]},
            config | {"expected": []},
            config | {"expected": ["501", "502"]},
        ):
            with self.assertRaises(ValueError):
                bound_read(self.page, self.binding | {"actions": bad})
        self.assertEqual(
            bound_read(self.page, self.binding | {"actions": config | {"receipt": "bad"}})[
                "status"
            ],
            "defer",
        )

    def test_explicit_lists(self):
        a, b = self.page["jobs"]
        page = self.page | {"jobs": [b, a | {"conclusion": "failure"}]}
        raw = dump(page).encode()
        expected = {"status": "answer", "value": [501, 502]}
        text = "Which jobs failed?"
        self.assertEqual(json.loads(invoke(*DIRECT, text, stdin=raw).stdout), expected)
        binding = json.loads(invoke(*DIRECT, text, "--make-binding", stdin=raw).stdout)
        self.assertEqual(bound_read(page, binding), expected)
        for alias in ("Which job IDs failed?", "List job IDs that failed."):
            self.assertEqual(bound_read(page, binding | {"question": alias}), expected)
        for other in (QUESTION, "How many jobs failed?", "Which jobs failed? Restart them."):
            self.assertEqual(bound_read(page, binding | {"question": other})["status"], "defer")
        for q in (QUESTION, "Which jobs failed last night?", "Which jobs was skipped?"):
            self.assertEqual(json.loads(invoke(*DIRECT, q, stdin=raw).stdout)["status"], "defer")
            invoke(*DIRECT, q, "--make-binding", stdin=raw, code=2)
        for request, value in (
            ("Which jobs failed?", [502]),
            ("Which jobs succeeded?", [501]),
            ("Which jobs timed out?", []),
            ("Which job IDs were cancelled?", []),
            ("List job IDs that were skipped.", []),
        ):
            result = json.loads(invoke(*DIRECT, request, stdin=self.raw).stdout)
            self.assertEqual(result, {"status": "answer", "value": value})
        self.assertEqual(bound_read(self.page, binding)["status"], "defer")
        self.assertEqual(
            bound_read(self.page, self.binding | {"question": text})["status"], "defer"
        )

    def test_list_size_and_delivery(self):
        q = "Which jobs failed?"
        job = self.page["jobs"][1]
        jobs = [job | {"id": i} for i in range(100, 0, -1)]
        page = {"total_count": 100, "jobs": jobs}
        result = answer(63, 2, page, q)
        self.assertEqual(result, {"status": "answer", "value": list(range(1, 101))})
        self.assertEqual(ReadReply(result).finish("A"), result)
        binding = make_binding(63, 2, page, q)
        self.assertEqual(bound_read(page | {"jobs": jobs[::-1]}, binding), result)
        for changed in ([], jobs[1:], [job, *jobs], [jobs[0], *jobs[:-1]]):
            invalid = {"total_count": len(changed), "jobs": changed}
            self.assertEqual(bound_read(invalid, binding)["status"], "defer")
            if len(changed) != 99:
                self.assertEqual(answer(63, 2, invalid, q)["status"], "defer")

    def test_no_mixed_modes(self):
        for args in [
            ("--actions", "63", "2"),
            ("--actions", "63", "2", "--demo"),
            ("--make-binding",),
            ("--make-binding", "--ask", QUESTION),
            (*DIRECT, QUESTION, "--expect", "bad"),
            (*DIRECT, QUESTION, "--contract", "bad"),
            (*DIRECT, QUESTION, "--bind", "bad"),
            (*DIRECT, QUESTION, "--pin", "bad"),
            (*DIRECT, QUESTION, "--grammar", "bad"),
            (*DIRECT, QUESTION, "--receipt"),
            (*DIRECT, QUESTION, "--serve", "bad"),
            ("--actions", "63", "2", "--key", "foo"),
        ]:
            self.assertFalse(invoke(*args, stdin=self.raw, code=2).stdout)

    def test_bound_mcp(self):
        with TemporaryDirectory() as temp:
            jobs = Path(temp, "jobs.json")
            bind = Path(temp, "jobs-request.json")
            jobs.write_bytes(self.raw)
            bind.write_text(dump(self.binding))
            self.assertEqual(json.loads(invoke("--bind", bind, stdin=self.raw).stdout), GOOD)
            _, _, pin, result = bind_files(jobs, bind)
            self.assertEqual(result, GOOD)
            for host in HOSTS:
                config = render(host, "jobs-demo", [], [], reads=jobs, binding=bind)
                self.assertIn(pin, config)
                self.assertNotIn(QUESTION, config)
                self.assertNotIn("conclusion", config)
            _, reply, *bad = exchange(jobs, bind, pin)
            self.assertEqual(json.loads(reply["result"]["content"][0]["text"]), GOOD)
            self.assertEqual([v["error"]["code"] for v in bad], [-32602, -32602])
            bind.write_text(dump(self.binding | {"question": "What job ID failed?"}))
            # A valid synonym is still different wording at startup.
            self.assertEqual(bind_files(jobs, bind)[-1], GOOD)
            _, reply, *_ = exchange(jobs, bind, pin)
            self.assertEqual(
                json.loads(reply["result"]["content"][0]["text"]),
                {"status": "defer", "reason": "snapshot"},
            )
