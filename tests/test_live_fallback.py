"""Policy, parser and accounting tests. No guest or model needed."""

import ast
import json
import unittest
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from bench.fallback import ledger, live, report
from bench.fallback.cases import TASKS, read
from bench.fallback.normalize import canonical
from bench.fallback.protocol import (
    MODELS,
    PINS,
    VIEWS,
    binding,
    parse,
    question,
    schedule,
    score_cases,
    view,
)
from bench.upstream.patches import function
from glyphwire._json import dump


class LiveFallback(unittest.TestCase):
    def test_preflight(self):
        data = ledger.reference()
        self.assertEqual(len(data), 12)
        self.assertEqual(len({p["slug"] for p in PINS.values()}), 6)
        self.assertFalse(
            {p["slug"] for p in PINS.values()}
            & {
                p["repo"]
                for p in json.loads(Path("results/upstream/pins.json").read_text()).values()
            }
        )
        self.assertEqual(sum(len(t["controls"]) for t in TASKS.values()), 41)
        self.assertEqual(sum(len(t["hidden"]) for t in TASKS.values()), 65)
        self.assertEqual(sum(len(group["failed"]) - 1 for group in data.values()), 48)
        self.assertEqual(
            [k for k in data if view(k, "full") == view(k, "short")], ["stride", "exponent"]
        )

    def test_balance(self):
        plan = list(schedule())
        self.assertEqual(len(plan), 96)
        first = plan[:48]
        self.assertEqual(
            Counter((p["model"], p["first"], p["pos"]) for p in first),
            {(m, a, i): 6 for m in MODELS for a in VIEWS for i in (0, 1)},
        )
        for p, q in zip(first, plan[:47:-1], strict=True):
            self.assertEqual(q, p | dict(block=2, pos=1 - p["pos"]))

    def test_reserved_answers_do_not_enter_question(self):
        for key, data in read("preflight").items():
            cut = {k: r[:1] for k, r in data.items() if k != "failed"}
            for kind in VIEWS:
                self.assertEqual(question(key, kind, data), question(key, kind, cut))
                self.assertEqual(binding(key, kind, data), binding(key, kind, cut))

    def test_build_doc_continuation_at_column_zero(self):
        snippet = PINS["build"]["snippet"]
        node = function(snippet["body"])
        self.assertTrue(ast.get_docstring(node))
        self.assertIn("build='build.10'", ast.get_docstring(node))
        self.assertNotIn("build='build.10'", view("build", "short"))

    def test_narrow_posthoc_parser(self):
        raw = dump(
            [["73", "        output.append(c)"], ["75", "    return ''.join(output).lower()"]]
        )
        self.assertEqual(parse("sigma", raw)["status"], "address")
        repaired = canonical("sigma", raw)
        self.assertEqual(
            json.loads(repaired),
            [[73, "        output.append(c)"], [75, "    return ''.join(output).lower()"]],
        )
        self.assertEqual(parse("sigma", repaired)["status"], "valid")
        self.assertIsNone(canonical("sigma", repaired))
        for addr in (
            None,
            True,
            73.0,
            "+73",
            "-73",
            "073",
            "73.0",
            "73 ",
            "７３",
            "0",
            "30",
            "10000000",
        ):
            self.assertIsNone(canonical("sigma", dump([[addr, "        output.append(c)"]])))
        self.assertIsNone(canonical("sigma", dump([["73", ""], [73, ""]])))
        self.assertIsNone(canonical("sigma", dump([["73", "    return ("]])))
        self.assertIsNone(
            canonical("sigma", dump([["75", "    return 1\ndef accidental(): pass"]]))
        )

    def test_check_boundaries(self):
        for k, t in TASKS.items():
            row = read("preflight")[k]
            n = 1 + len(t["controls"])
            self.assertEqual(score_cases(k, row["base"][:n]), [0])
            self.assertEqual(score_cases(k, row["fixed"][n:], True), [])
            self.assertTrue(score_cases(k, row["base"][n:], True))
            with self.assertRaises(ValueError):
                score_cases(k, [])

    def test_real_loop_with_stub_checks(self):
        class Stub:
            def __init__(self):
                self.prompts = []

            def session(self, model, prompt, tools, *args, **kwargs):
                self.prompts.append(prompt)
                self.guard = (model, tools, kwargs)
                return dict(reply="[]", steps=[[12, 0]], output=4, seconds=0.01, calls=0)

        first = next(schedule())
        fake = Stub()
        check = read("preflight")[first["task"]]
        n = 1 + len(TASKS[first["task"]]["controls"])
        outcomes = [
            dict(check="evaluated", failed=[0], observed=check["base"][:n]),
            dict(check="evaluated", failed=[], observed=check["fixed"][:n]),
        ]
        with TemporaryDirectory() as root:
            path = Path(root) / "raw"
            with (
                patch.object(live, "schedule", return_value=[first]),
                patch.object(live, "check", side_effect=outcomes),
                redirect_stdout(StringIO()),
            ):
                live.run(fake, None, path)
            rows = list(map(json.loads, path.read_text().splitlines()))
            self.assertEqual([r["view"] for r in rows], ["full", "short"])
            self.assertEqual(len(fake.prompts), 2)
            self.assertEqual(fake.guard, (first["model"], [], {"max_calls": 0}))
            self.assertEqual(
                fake.prompts[1], question(first["task"], "short", read("preflight")[first["task"]])
            )
            self.assertNotIn("[] was incorrect", fake.prompts[1])
            with patch.object(live, "schedule", return_value=[first]):
                live.run(fake, None, path)
            self.assertEqual(len(fake.prompts), 2)

    def test_retry_and_cache_charged(self):
        one = next(schedule()) | dict(
            job=1, failed=[0], steps=[[21, 7]], output=5, generation=2, gate=1, elapsed=3
        )
        two = one | dict(failed=[], steps=[[25, 1]], output=3)
        baseline = report.aggregate([two], [two])
        candidate = report.aggregate([one, two], [one, two])
        self.assertEqual(
            [
                candidate[k]
                for k in ("tokens", "uncached", "elapsed", "turns", "retries", "rescued")
            ],
            [54, 38, 6, 2, 1, 1],
        )
        self.assertEqual(
            report.summarize([(baseline, candidate)])["extra_turns"], [candidate["id"]]
        )
        self.assertTrue(report.evaluate([(baseline, candidate)])["flags"])
        escaped = report.aggregate([two], [one])
        self.assertTrue(escaped["escapes"])
        self.assertFalse(escaped["passed"])
        self.assertTrue(report.aggregate([one, one], [two, two])["exhausted"])

    def test_no_fuzzy_json_repair(self):
        from bench.fallback.normalize import correction

        text = dump([[73, "        output.append(c)"]])
        self.assertEqual(correction("sigma", text + "]"), ("bracket", text))
        for bad in (
            text + "]]",
            text + " msg",
            text + "]#",
            text[:-1],
            text,
            dump([["73", "        output.append(c)"]]) + "]",
        ):
            self.assertEqual(correction("sigma", bad), (None, None))

    @staticmethod
    def failed_pair():
        first = next(schedule())
        task = first["task"]
        data = read("preflight")[task]
        invalid = dict(
            reply="[]",
            steps=[[55, 0]],
            output=1,
            calls=0,
            seconds=0.01,
            generation=0.02,
            gate=0.01,
            elapsed=0.03,
            status="shape",
            check="invalid",
            observed=None,
            patch=None,
            failed=score_cases(task, None),
        )
        return [
            first | invalid | dict(job=1, view=v, attempt=i + 1, prompt=binding(task, v, data))
            for i, v in enumerate(VIEWS)
        ]

    def test_schedule_rejects_missing_extra_or_modified_attempt(self):
        def observed(rows):
            with patch.object(ledger, "schedule", return_value=[next(schedule())]):
                return list(ledger.jobs("\n".join(map(dump, rows))))

        a, b = self.failed_pair()
        self.assertEqual(observed([a, b]), [[a, b]])
        for rows in (
            [a],
            [a, b, b],
            [a, b | {"view": "full"}],
            [b, a],
            [a, b | {"failed": []}],
            [a, b | {"elapsed": 0.2}],
            [a, b | {"steps": [[0, 2]]}],
            [a | {"prompt": "unknown"}, b],
            [a | {"model": "other"}, b],
        ):
            with self.assertRaises(ValueError):
                observed(rows)

    def test_diagnostic_has_the_same_content_and_no_reserved_inputs(self):
        from bench.fallback.feedback import facts, prompt

        one, two = self.failed_pair()
        for mode in ("rows", "plain"):
            text = prompt(one, two, mode)
            self.assertIn(facts(one), text)
            self.assertIn(dump(one["reply"]), text)
        key = one["task"]
        outcomes = read("preflight")[key]["base"]
        n = len(TASKS[key]["controls"]) + 1
        broken = one | dict(status="valid", check="evaluated", failed=[0], observed=outcomes[:n])
        for mode in ("rows", "plain"):
            text = prompt(broken, two, mode)
            self.assertIn(TASKS[key]["example"], text)
            self.assertNotIn(TASKS[key]["hidden"][0], text)

    def test_grade_order_and_resume(self):
        from bench.fallback import grade

        trials = self.failed_pair()

        def fake(engine, key, reply, hidden=False):
            return parse(key, reply) | dict(
                check="invalid", observed=None, failed=score_cases(key, None, hidden)
            )

        with TemporaryDirectory() as folder:
            live_path = Path(folder) / "trace"
            live_path.write_text("")
            log = Path(folder) / "grades"
            with (
                patch.object(grade, "jobs", return_value=[trials]),
                patch.object(grade, "Engine"),
                patch.object(grade, "check", side_effect=fake) as invoke,
                redirect_stdout(StringIO()),
            ):
                grade.grade(live_path, log, True, 2)
                self.assertEqual(invoke.call_count, 4)
                data = list(map(json.loads, log.read_text().splitlines()))
                self.assertEqual([r["attempt"] for r in data], [1, 2])
                grade.grade(live_path, log, True, 2)
                self.assertEqual(invoke.call_count, 4)
                log.write_text(dump(data[1]) + "\n")
                with self.assertRaisesRegex(ValueError, "resume"):
                    grade.grade(live_path, log)
