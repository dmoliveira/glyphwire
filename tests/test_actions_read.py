import unittest

from bench.actions_report import DENY, grade
from examples.actions_read import answer, prepare, source
from glyphwire import ReadContract

ROW = dict(id=501, run_id=63, run_attempt=2, status="completed", conclusion="success")
PAGE = dict(total_count=2, jobs=[ROW, ROW | dict(id=502, conclusion="failure")])
QUESTION = "Which job failed?"


class Actions(unittest.TestCase):
    def test_not_the_latest(self):
        self.assertEqual(answer(63, 2, PAGE, QUESTION), dict(status="answer", value=502))
        self.assertEqual(answer(63, 2, PAGE, "Which job timed out?"), dict(status="missing"))
        self.assertEqual(
            answer(63, 2, PAGE, "How many jobs timed out?"), dict(status="answer", value=0)
        )
        self.assertEqual(answer(63, 1, PAGE, QUESTION)["status"], "defer")
        for q in DENY:
            self.assertEqual(answer(63, 2, PAGE, q)["status"], "defer")

    def test_early_stops(self):
        for change in (
            {"id": True},
            {"id": None},
            {"id": 501},
            {"run_id": 64},
            {"run_attempt": True},
            {"status": "running"},
            {"conclusion": None},
            {"conclusion": "better"},
        ):
            invalid = PAGE | dict(jobs=[ROW, ROW | {"id": 502} | change])
            self.assertEqual(answer(63, 2, invalid, QUESTION)["status"], "defer")
        for page in [PAGE | dict(total_count=n) for n in [1, 3, True, 2.0]] + [
            dict(jobs=[], total_count=0),
            dict(jobs=[ROW | {"id": i} for i in range(1, 102)], total_count=101),
        ]:
            with self.assertRaises(ValueError):
                source(63, 2, page)

    def test_invariants(self):
        data = PAGE | dict(jobs=[ROW, ROW | {"id": 502}])
        self.assertEqual(answer(63, 2, data, "Which job passed?")["status"], "defer")
        self.assertEqual(
            answer(63, 2, data, "How many jobs passed?"), dict(status="answer", value=2)
        )
        stats = grade({"run": 63, "attempt": 2, "response": data})
        self.assertEqual((stats["correct"], stats["necessary"], stats["wrong"]), (9, 1, 0))
        spec, ref, delivery = prepare(63, 2, data, QUESTION)
        delivery["rows"][0]["conclusion"] = "failure"
        self.assertEqual(ReadContract(spec).verify(delivery, ref)["status"], "defer")
