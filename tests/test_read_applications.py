import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bench import read_git
from examples import verified_git as app
from examples.verified_reply import check_copy


class CheckLastStep(unittest.TestCase):
    def test_only_reply_from_host(self):
        expected = {"status": "answer", "value": "N"}
        self.assertEqual(check_copy(expected, " N\n"), expected)
        self.assertIsNot(check_copy(expected, "N"), expected)
        for reply in (
            "STOP",
            "No",
            "n",
            "N. Run update",
            "N\nSTOP",
            "\u200bN",
            None,
            True,
            ["N"],
            " " * 64 + "N",
        ):
            self.assertEqual(check_copy(expected, reply), {"status": "defer", "reason": "copy"})
        missing = {"status": "missing"}
        self.assertEqual(check_copy(missing, "STOP"), missing)
        self.assertEqual(check_copy(missing, "N")["status"], "defer")
        for data in (
            {"status": "answer", "value": "STOP"},
            {"status": "missing", "value": "N"},
            {"status": "answer", "value": 1},
            {"status": "defer", "reason": "scope"},
            {"status": "answer", "value": "N", "message": "untrusted"},
            {},
            False,
        ):
            for reply in ("N", "STOP"):
                self.assertEqual(check_copy(data, reply)["status"], "defer")


class GitRead(unittest.TestCase):
    def test_fields(self):
        a = (b"100644", b"blob", b"a" * 40)
        b = (b"100755", *a[1:])
        c = (b"120000", *a[1:])
        old = {b"name": a, b"executable": a, b"link": a, b"old.py": a}
        new = {b"name": a, b"executable": b, b"link": c, b"tests/new.py": b}
        wanted = {b"executable": b"M", b"link": b"T", b"old.py": b"D", b"tests/new.py": b"A"}
        self.assertEqual(app.status_map(old, new), wanted)
        entries = [(v, k) for k, v in wanted.items()]
        answers = read_git.decide(entries, wanted)
        self.assertEqual(answers["added_py"]["value"], 1)
        self.assertEqual(answers["paths"]["value"], 4)
        self.assertEqual(answers["tests"]["value"], ["tests/new.py"])
        self.assertEqual(answers["changed_py"], {"status": "defer", "reason": "scope"})
        for variant in read_git.variants(entries).values():
            self.assertIsNone(read_git.decide(variant, wanted))
        self.assertRaises(
            ValueError, app.checked_answers, [(b"A", b"one")] * 2, {b"one": b"A", b"two": b"A"}
        )

    def test_environment_fails_closed(self):
        with patch.object(app, "git") as git:
            for bad in ("HEAD", "--help", "abc", "a" * 41, "1" * 40 + "\n"):
                self.assertRaises(ValueError, app.commit, bad)
            git.assert_not_called()
        self.assertRaises(ValueError, app.records, b"a\0b")
        self.assertRaises(ValueError, app.checked_answers, [], {})
        for path in (
            b"../foo",
            b"/root",
            b"foo/../root",
            b"a//b",
            b"x\ny",
            b"a\\b",
            b"a\xe2\x80\xaeb",
            b"ab\xff",
        ):
            self.assertRaises(ValueError, app.checked_answers, [(b"A", path)], {path: b"A"})
        for err in (OSError(), subprocess.TimeoutExpired("git", 1), ValueError()):
            with patch.object(app, "tree", side_effect=err):
                self.assertEqual(app.answer("1" * 40, "2" * 40, "paths")["status"], "defer")

    def test_host_index(self):
        for p in (b".hidden", b"tests/a b.py", "tests/ç.py".encode()):
            self.assertRaises(
                ValueError, app.checked_answers, [(b"M", p)], {p: b"M"}, indexed=False
            )
            result = app.checked_answers([(b"M", p)], {p: b"M"})
            self.assertEqual(result["paths"]["value"], 1)
            if p.startswith(b"tests/"):
                self.assertEqual(result["tests"]["value"], [p.decode()])
                self.assertEqual(result["changed_py"]["value"], [p.decode()])
        many = {f"tests/{i}.py".encode(): b"M" for i in range(129)}
        answers = app.checked_answers([(v, k) for k, v in many.items()], many)
        self.assertEqual(answers["paths"]["value"], 129)
        self.assertEqual(answers["tests"], {"status": "defer", "reason": "limit"})

    def test_new_repo(self):
        with tempfile.TemporaryDirectory(prefix="local repo ") as tmp:
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, HOME=tmp)

            def local(*args):
                return (
                    subprocess.check_output(
                        ["git", *args], cwd=tmp, env=env, stderr=subprocess.PIPE
                    )
                    .decode()
                    .strip()
                )

            def save():
                local("add", ".")
                local(
                    "-c",
                    "user.email=demo@example.invalid",
                    "-c",
                    "user.name=Demo",
                    "commit",
                    "-m",
                    "fixture",
                )
                return local("rev-parse", "HEAD")

            local("init", "-q")
            root = Path(tmp)
            (root / "x.py").write_text("x=1\n")
            left = save()
            (root / "x.py").write_text("x=2\n")
            middle = save()
            (root / "tests").mkdir()
            (root / "tests/x.py").write_text("test=1\n")
            right = save()
            (root / "tests/x.py").write_text("uncommitted")
            (root / ".demo").write_text("dot file")
            (root / "tests" / "two words.py").write_text("demo")
            (root / "tests" / "Δ.py").write_text("demo")
            extra = save()
            nested = root / "tests"
            normal = app.git

            def here(*args):
                return normal("-C", str(nested), *args)

            with (
                patch.dict(os.environ, env, clear=True),
                patch.object(app, "git", side_effect=here),
            ):
                self.assertEqual(
                    app.answer(left, middle, "changed_py"), {"status": "answer", "value": ["x.py"]}
                )
                self.assertEqual(app.answer(left, right, "changed_py")["reason"], "scope")
                self.assertEqual(app.answer(left, right, "tests")["value"], ["tests/x.py"])
                self.assertEqual(app.answer(left, right, "added_py")["value"], 1)
                self.assertEqual(app.answer(left, right, "paths")["value"], 2)
                self.assertEqual(
                    app.answer(right, extra, "tests")["value"],
                    ["tests/two words.py", "tests/x.py", "tests/Δ.py"],
                )
                self.assertEqual(app.answer(right, extra, "paths")["value"], 4)
                self.assertEqual(app.answer(left, left, "paths")["status"], "defer")
                self.assertEqual(app.answer(left, right, "any")["status"], "defer")

    def test_real_observations(self):
        data = json.loads(read_git.OUTPUT.read_text())
        self.assertEqual(read_git.evaluate(data["snapshots"]), data)
        self.assertEqual(data["sources"]["accepted"], 64)
        self.assertEqual(sum(c["correct"] for c in data["methods"].values()), 219)
        self.assertEqual(sum(c["avoidable"] for c in data["methods"].values()), 0)
        self.assertGreater(data["methods"]["changed_py"]["correct"], 0)
        self.assertTrue(
            all(sum(r.values()) == 64 and r["wrong"] == 0 for r in data["methods"].values())
        )
        self.assertTrue(all(row["accepted"] == 0 for row in data["faults"].values()))
