import ast
import unittest

from bench.guard28.operation import expand
from bench.guard28.report import resolve
from bench.guard28.study import TASKS, guard, source
from glyphwire._json import dump


class Guard(unittest.TestCase):
    def test_every_address(self):
        for k, t in TASKS.items():
            for shift in (False, True):
                lines = source(k, shift)
                ast.parse("\n".join(lines))
                self.assertEqual(len(set(t["names"])), len(t["names"]))
                for name in t["names"]:
                    i = lines.index(guard(name))
                    n = t["start"] + i
                    text = guard(name, True)
                    expected = lines.copy()
                    expected[i] = text
                    for arm, e in (
                        ("line", [n, text]),
                        ("pair", [n, name, text]),
                        ("name", [name, text]),
                    ):
                        self.assertEqual(
                            resolve(lines, t["start"], arm, dump([e])), ("applied", expected)
                        )
                    self.assertEqual(
                        resolve(lines, t["start"], "name", expand(dump([name]))),
                        ("applied", expected),
                    )

    def test_bad_requests(self):
        lines = [guard("x"), guard("y")]
        x = guard("x", True)
        for arm, payload in (
            ("line", [[True, x]]),
            ("pair", [[2, "x", x]]),
            ("pair", [[2, "y", x]]),
            ("name", [["x", x], ["x", x]]),
            ("name", [["z", x]]),
            ("name", [["x", x], ["y", "other"]]),
            ("name", [["x", x + "\n"]]),
        ):
            self.assertIsNone(resolve(lines, 1, arm, dump(payload))[1])
        for raw in ("null", "{}", "false", "[]", "[2]", '["x","z"]', '["x","x"]', '["x)"]'):
            self.assertIsNone(resolve(lines, 1, "name", expand(raw))[1])
        self.assertEqual(resolve(lines * 2, 1, "name", expand('["x"]')), ("ambiguous", None))

    def test_inferred_rule(self):
        text = dump([[1469, guard("item", True)]])
        lines = [guard("item"), guard("precision")]
        self.assertEqual(resolve(lines, 1468, "line", text, True), ("subject", None))
        self.assertEqual(resolve(lines, 1468, "line", text)[0], "applied")

    def test_archived(self):
        import json

        from bench.guard28 import audit, controls, operation, report
        from bench.guard28.study import OUT

        for file, data in (
            ("summary", report.analyze()),
            ("operation/summary", operation.analyze(OUT)),
            ("audit", audit.audit()),
            ("controls", controls.controls()),
        ):
            self.assertEqual(data, json.loads((OUT / (file + ".json")).read_text()))

    def test_valid_but_wrong_subject(self):
        from bench.guard28.report import score

        k = "size"
        other = next(n for n in TASKS[k]["names"] if n not in TASKS[k]["targets"])
        row = dict(task=k, arm="name", reply=expand(dump([other])))
        self.assertEqual(score(row)["status"], "wrong")

    def test_scope_counts(self):
        from bench.guard28.coverage import census

        counts = census("""def outer(x):
    if isinstance(x,int):
        return isinstance(x,float)
    def inner(x):
        return isinstance(x,int)
    return isinstance(x.attr,int)
""")
        self.assertEqual(counts["calls"], 4)
        self.assertEqual(counts["simple"], 3)
        self.assertEqual(counts["unique"], 1)
        self.assertEqual(counts["typed_unique"], 3)
        self.assertEqual(counts["int_unique"], 2)
