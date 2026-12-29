import json
import operator
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from glyphwire import EditSlot
from glyphwire._json import MAX_INT
from glyphwire.delta import select_frame


class SelectionEdit(unittest.TestCase):
    def setUp(self):
        self.src = "def valid(age):\r\n\treturn  age   >  18\r\n"
        self.slot = EditSlot(self.src, "B", 2)
        self.body = dict(
            source=self.src,
            current=self.src,
            ref="B",
            line=2,
            choices=["age>18", "age>=18", "age<18", "age<=18"],
            checks=[[16, False], [17, False], [18, True], [19, True]],
        )

    def test_exact_snapshot_and_one_candidate(self):
        preview = {"status": "preview", "source": self.src.replace(">", ">="), "reply": "age>=18"}
        self.assertEqual(select_frame(self.body), preview)
        self.assertEqual(select_frame(dict(self.body, choices=self.body["choices"][::-1])), preview)
        for bad in ("", self.src.replace("\r", ""), self.src + "#", None, False):
            with self.assertRaisesRegex(ValueError, "stale"):
                select_frame(dict(self.body, current=bad))
        self.assertEqual(
            select_frame(
                dict(self.body, checks=[[17, False], [18, False], [19, True]], choices=["age<18"])
            ),
            {"status": "held"},
        )

    def test_underspecified_or_conflicting(self):
        for checks, want in [
            ([[18, True]], {"status": "ambiguous", "matches": 2}),
            ([[18, False]], {"status": "held"}),
            ([[18, True], [18, False]], {"status": "no-match"}),
            ([[18, 1]], {"status": "no-match"}),
            ([[18, 0]], {"status": "no-match"}),
        ]:
            self.assertEqual(select_frame(dict(self.body, checks=checks)), want)
        self.assertEqual(select_frame(dict(self.body, choices=["age<18"])), {"status": "no-match"})

    def test_no_python_evaluation(self):
        for expr in [
            "x>18",
            "age >=18",
            "age>=018",
            "STOP",
            "age>18; print(1)",
            "age>=18\n",
            "",
            2,
            True,
            {},
            None,
        ]:
            with self.assertRaises(ValueError):
                select_frame(dict(self.body, choices=["age>=18", expr]))
        src = "return True > 18"
        with self.assertRaises(ValueError):
            EditSlot(src, "B", 1).select_preview(src, ["True>=18"], [[18, True]])

    def test_validates_every_choice_before_hold(self):
        for choices in [
            None,
            [],
            ["age>18"] * 2,
            ["age>18", "STOP"],
            ["age>" + str(i) for i in range(27)],
            "age>10",
        ]:
            with self.assertRaises(ValueError):
                select_frame(dict(self.body, choices=choices, checks=[[18, False]]))
        choices = ["age==" + str(i) for i in range(26)]
        self.assertEqual(
            select_frame(
                dict(self.body, choices=choices, checks=[[17, False], [18, True], [19, False]])
            )["reply"],
            "age==18",
        )

    def test_bounds_and_types(self):
        bound = MAX_INT
        for bad in [
            [],
            None,
            (),
            [[1, False]] * 4097,
            [[1]],
            [[False, 1]],
            [[0, 0.0]],
            [[0, bound + 1]],
            [[0, -bound - 1]],
            [[bound + 1, False]],
            [[-bound - 1, 0]],
            [[1, "false"]],
            [{"input": 1, "expected": 1}],
            [[0, None]],
            [[0, True, "comment"]],
        ]:
            with self.assertRaises(ValueError):
                select_frame(dict(self.body, checks=bad))
        self.assertEqual(
            self.slot.select_preview(
                self.src, ["age*1"], [(-bound, -bound), (bound, bound)] * 2048
            )["reply"],
            "age*1",
        )
        # Integer 1 never satisfies a boolean True, or vice versa.
        self.assertEqual(
            self.slot.select_preview(self.src, ["age*1"], [[1, True]]), {"status": "no-match"}
        )

    def test_nine_operators_are_distinct_when_identifiable(self):
        ops = dict(
            zip(
                (">", ">=", "<", "<=", "==", "!=", "+", "-", "*"),
                (
                    operator.gt,
                    operator.ge,
                    operator.lt,
                    operator.le,
                    operator.eq,
                    operator.ne,
                    operator.add,
                    operator.sub,
                    operator.mul,
                ),
                strict=True,
            )
        )
        choices = [f"age{op}4" for op in ops]
        for op, fn in ops.items():
            checks = [(n, fn(n, 4)) for n in (-1, 0, 3, 4, 5, 18)]
            self.assertEqual(
                self.slot.select_preview(self.src, choices, checks)["reply"], f"age{op}4"
            )

    def test_rejects_envelope_changes(self):
        for field in self.body:
            with self.assertRaises(ValueError):
                select_frame({k: v for k, v in self.body.items() if k != field})
        for invalid in [
            None,
            [],
            dict(self.body, command="exit"),
            dict(self.body, path="source.py"),
        ]:
            with self.assertRaises(ValueError):
                select_frame(invalid)

    def test_cli_in_an_empty_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(__file__).resolve().parents[1]
            cmd = [
                sys.executable,
                "-I",
                "-c",
                f"import sys;sys.path.insert(0,{str(root)!r});from glyphwire.cli import main;sys.exit(main())",
                "edit-select",
            ]
            for body in [self.body, dict(self.body, path="age.py")]:
                res = subprocess.run(
                    cmd, cwd=tmp, input=json.dumps(body), capture_output=True, text=True, timeout=30
                )
                if "path" in body:
                    self.assertEqual(res.returncode, 2)
                    self.assertEqual(res.stdout, "")
                else:
                    self.assertEqual(res.returncode, 0, res.stderr)
                    self.assertEqual(json.loads(res.stdout), select_frame(body))
            self.assertEqual(list(Path(tmp).iterdir()), [])
