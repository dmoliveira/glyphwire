"""Study 21. None of these tests run model-written code or contact a provider."""

import ast
import unittest
from collections import Counter

from bench.checked_edits import protocol as p
from bench.checked_edits.cases import CASES, calls
from bench.checked_edits.report import aggregate, bootstrap, compare
from bench.checked_edits.selection import choose, counts, variants
from bench.checked_edits.trial import control_plan, references, results, validate
from bench.upstream.patches import identity
from glyphwire._json import dump


class FormatTests(unittest.TestCase):
    def test_schedule_balance(self):
        jobs = list(p.schedule())
        self.assertEqual(len(jobs), 144)
        for m in p.MODELS:
            rows = [j for j in jobs if j["model"] == m]
            orders = [tuple(j["arm"] for j in rows if j["task"] == k) for k in CASES]
            self.assertEqual(Counter(orders), Counter({x: 4 for x in p.ORDER}))
            self.assertEqual(set(Counter((j["arm"], j["pos"]) for j in rows).values()), {8})
        self.assertEqual(
            Counter(j["model"] for j in jobs[::6]), Counter(dict.fromkeys(p.MODELS, 12))
        )

    def test_all_examples_diagnose_a_defect(self):
        refs = references()
        self.assertEqual(sum(len(calls(k)) for k in refs), 480)
        self.assertEqual(sum(len(x["changes"]) - 1 for x in refs.values()), 142)
        self.assertEqual(len({v["slug"] for v in p.PINS.values()}), 14)
        self.assertEqual(
            {k for k in CASES if p.view(k, "full") == p.view(k, "trim")},
            {"option", "timestamp", "duration", "argument"},
        )

    def test_prompt_never_draws_from_grade(self):
        for k, r in references().items():
            for mode in p.ARMS:
                fake = {side: r[side][:1] for side in ("base", "fixed")}
                self.assertEqual(p.message(k, mode, fake), p.message(k, mode, r))

    def test_quoted_line_requires_exact_address(self):
        line = (
            p.PINS["plural"]["before"]["start"]
            + len(p.PINS["plural"]["before"]["body"].splitlines())
            - 1
        )
        text = "    return 'example'"
        a = p.decode("plural", "trim", dump([[line, text]]))
        b = p.decode("plural", "full", dump([[str(line), text]]))
        self.assertEqual((a[0], a[1], b[1]), (b[0], 0, 1))
        for n in (
            True,
            0,
            -1,
            str(line) + ".0",
            "0" + str(line),
            str(line) + " ",
            f"+{line}",
            "１２",
            "10000000",
            9999999,
        ):
            self.assertIsNone(p.parse("plural", "trim", dump([[n, text]]))["patch"])
        self.assertEqual(
            p.parse("plural", "full", dump([[str(line), text], [line, text]]))["status"], "address"
        )

    def test_literal_and_numbered_agree(self):
        s = p.PINS["plural"]["before"]
        old, new = "math.floor(float(count))", "float(count)"
        line, text = next(
            (i, line) for i, line in enumerate(s["body"].splitlines(), s["start"]) if old in line
        )
        a = p.decode("plural", "literal", dump([[old, new]]))
        b = p.decode("plural", "trim", dump([[line, text.replace(old, new)]]))
        self.assertEqual(a, b)

    def test_ambiguous_matches_and_scope(self):
        for old, new, code in [
            ("fat32", "fat3", "ambiguous"),
            ("fat000", "fat", "absent"),
            ("def _mac_binary_formats", "def f", "absent"),
            ("", "value", "anchor"),
            ("formats =", "formats =", "anchor"),
            ("formats =", "pass\nx =", "scope"),
        ]:
            status = p.parse("tag", "literal", dump([[old, new]]))["status"]
            if code == "scope":
                self.assertNotEqual(status, "valid")
            else:
                self.assertEqual(status, code)

    def test_no_overlaps_or_cascades(self):
        edits = [["float(count)", "1"], ["math.floor(float(count))", "2"]]
        self.assertEqual(p.parse("plural", "literal", dump(edits))["status"], "overlap")
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            p.literal(dict(body="def f():\n    return 'aaa'", omit=[], start=1), [["aa", "b"]])
        s = dict(body="def f():\n    return a+b", omit=[], start=1)
        self.assertEqual(p.literal(s, [["a", "b"], ["b", "c"]]), "def f():\n    return b+c")

    def test_omissions_are_protected(self):
        s = dict(
            body='def f():\n    "docs"\n    x=1\n    # keep\n    return x', omit=[2, 4], start=1
        )
        for old, code in [("keep", "hidden"), ("docs", "absent"), ("1\n    # keep", "hidden")]:
            with self.assertRaisesRegex(ValueError, code):
                p.literal(s, [[old, "x"]])

    def test_invalid_reply_never_counts_as_success(self):
        for raw in (
            "{}",
            "[]",
            "[true]",
            "null",
            "[[true,9]]",
            dump([["a", "x\0"]]),
            dump([["a", "x" * 16385]]),
        ):
            self.assertIsNone(p.parse("plural", "literal", raw)["patch"])
        for mode in p.ARMS:
            self.assertIsNone(p.parse("plural", mode, "no edit")["patch"])


class PolicyTests(unittest.TestCase):
    def test_gate_is_separate(self):
        r = references()["hour"]
        self.assertEqual(results(r, r["base"][:7]), [0])
        self.assertTrue(results(r, r["base"][7:], True))
        self.assertEqual(results(r, r["fixed"][:7]), [])
        self.assertEqual(len(results(r, None)), 7)
        with self.assertRaises(ValueError):
            results(r, r["fixed"][:5])

    def test_first_failure_per_task_and_model(self):
        fake = []
        for i, job in enumerate(p.schedule(), 1):
            fake.append([job, job | dict(job=i, view="full", attempt=2)])
        selected = list(control_plan(fake))
        self.assertEqual(len(selected), 12)
        self.assertEqual([r["job"] for r in selected], list(range(1, 37, 3)))

    def test_bad_report_cannot_flip_a_grade(self):
        r = references()["timestamp"]
        row = dict(
            task="timestamp",
            view="full",
            reply="[]",
            status="shape",
            normalized=0,
            patch=None,
            check="invalid",
            observed=None,
            failed=[],
        )
        with self.assertRaises(ValueError):
            validate(row, r)
        validate(row | dict(failed=list(range(7))), r)

    def test_retries_are_charged_and_extra_turns_flagged(self):
        row = dict(
            task="hour",
            arm="full",
            model=p.MODELS[0],
            job=1,
            pos=0,
            steps=[[80, 10]],
            output=7,
            failed=[],
            observed=[],
            gate=0.1,
            generation=0.2,
            elapsed=0.3,
        )
        a = aggregate([row], [row])
        b = aggregate([row | dict(failed=[0]), row], [row, row])
        self.assertEqual(
            (b["tokens"], b["uncached"], b["turns"], b["rescued"]), (174, 140, 2, True)
        )
        self.assertEqual(compare([(a, b)])["extra"], [1])
        self.assertEqual(bootstrap([(b, a)], 10)["tokens"], [50, 50])
        self.assertEqual(bootstrap([], 10), {})

    def test_hidden_failure_is_a_false_acceptance(self):
        row = dict(
            task="plural",
            arm="full",
            model=p.MODELS[0],
            job=1,
            pos=0,
            steps=[[21, 0]],
            output=3,
            failed=[],
            observed=[],
            gate=0.1,
            generation=0.2,
            elapsed=0.3,
        )
        final = aggregate([row], [dict(failed=[2])])
        self.assertFalse(final["passed"])
        self.assertTrue(final["escapes"])


class SelectionTests(unittest.TestCase):
    def test_training_ties_and_duplicates(self):
        self.assertEqual(choose([]), (1, 2))
        self.assertEqual(choose([[3], [5], [5], []]), (3, 5))
        self.assertEqual(choose([[5]] * 30 + [[1], [4]]), (1, 4))
        self.assertEqual(counts([[3], [], [5]], (3, 5))["chosen"], 2)
        self.assertAlmostEqual(counts([[1]], (1, 2))["random"], 1 / 3)

    def test_distinct_operators_and_unchanged_loop(self):
        code = "def f(a=5):\n    while a < 0:\n        a+=1\n    if a > 1: return True\n    return False"
        for old in (True, False):
            out = list(variants(code, old))
            self.assertEqual(len(out), len({identity(s) for _, s in out}))
            for _, src in out:
                tree = ast.parse(src).body[0]
                self.assertEqual(ast.dump(tree.body[0]), ast.dump(ast.parse(code).body[0].body[0]))
                self.assertEqual(tree.args.defaults[0].value, 5)


class PreviewTests(unittest.TestCase):
    text = 'raise ValueError("never executed")\nclass T:\n    def f(self, y):\n        "help"\n        return y+1\n'

    def test_preview_works_on_unimportable_module(self):
        from bench.checked_edits.preview import prepare, preview

        meta, s = prepare(self.text, "T.f")
        self.assertNotIn("help", meta["source"])
        self.assertNotIn("raise", meta["source"])
        out = preview(self.text, "T.f", meta["binding"], '[["y+1","y+2"]]')
        self.assertIn("+        return y+2", out["diff"])
        self.assertNotIn('+        "help"', out["diff"])
        self.assertEqual(out["status"], "unexecuted preview")

    def test_source_binding_and_structure(self):
        from bench.checked_edits.preview import prepare, preview

        meta, _ = prepare(self.text, "T.f")
        with self.assertRaisesRegex(ValueError, "stale"):
            preview("# earlier change\n" + self.text, "T.f", meta["binding"], '[["1","2"]]')
        for edit in (
            [],
            [["y+1", "y+2\n    pass"]],
            [['"help"', '"x"']],
            [["1", False]],
            [["1", "\tf()"]],
        ):
            with self.assertRaises((ValueError, SyntaxError)):
                preview(self.text, "T.f", meta["binding"], dump(edit))

    def test_unsupported_input(self):
        from bench.checked_edits.preview import prepare

        for text in (
            "def f(): pass",
            'def f():\n    "help"',
            "def f():\n\tpass",
            "def f():\r\n    pass",
            "def f():\n    pass\ndef f():\n    pass",
        ):
            with self.assertRaises(ValueError):
                prepare(text, "f")


class SensitivityTests(unittest.TestCase):
    def test_error_class_check_rejects_mixed_mismatches(self):
        from bench.checked_edits.report import exception_sensitivity

        ref = references()["column"]["fixed"]
        live = dict(
            task="column",
            model=p.MODELS[0],
            arm="literal",
            observed=ref[:6] + [["raise", "ValueError"]],
        )
        g = dict(observed=ref[7:])
        self.assertEqual(exception_sensitivity({87: [(live, g)]})[0]["indexes"], [6])
        live["observed"][1] = ["return", "bad"]
        self.assertEqual(exception_sensitivity({87: [(live, g)]}), [])


class RandomBaselineTests(unittest.TestCase):
    def test_uniform_pair_distribution(self):
        from bench.checked_edits.selection import random_tail

        # Each issue has five pairs out of fifteen that include one useful check.
        result = random_tail([[[1]], [[2]], []], 2)
        self.assertAlmostEqual(result["at_least"], 1 / 9)
        self.assertAlmostEqual(result["mean"], 2 / 3)
        self.assertEqual(random_tail([[]], 0)["at_least"], 1)


class ExploratoryTests(unittest.TestCase):
    def test_docstring_split_leaves_body_and_marks_review(self):
        from bench.checked_edits.followup import separate

        row = dict(task="fraction", job=1, attempt=1, model="test", view="full", status="address")
        doc = [1742, "        Truncate to the required precision."]
        code = [1745, "        value = 1"]

        def split(pairs):
            return separate(row | dict(reply=dump(pairs)))

        out = split([doc, code])
        self.assertEqual(out["reply"], dump([code]))
        self.assertEqual(out["review"], [doc])
        for pairs in (
            [doc],
            [code],
            [doc, code, code],
            [doc, doc, code],
            [doc, code, [1739, ""]],
            [code, doc, [1747, ""]],
            [doc, [1745, "=invalid"]],
        ):
            self.assertIsNone(split(pairs))

    def test_counted_exact_nodes_only(self):
        from bench.checked_edits.counted import counted
        from bench.upstream.prepare import snippet

        name = p.PINS["name"]["before"]
        old = "obj.__class__"
        triple = [old, "type(obj)", 4]
        self.assertEqual(counted(name, triple), name["body"].replace(old, "type(obj)"))
        tag = p.PINS["tag"]["before"]
        self.assertEqual(
            counted(tag, ['"fat32"', '"fat3"', 3]), tag["body"].replace('"fat32"', '"fat3"')
        )
        for bad in (0, 1, True, 4.0, "4", 5, 65):
            with self.assertRaises(ValueError):
                counted(name, [old, "type(obj)", bad])
        for bad in ([old, "a\nb", 4], ["__class__", "kind", 4], [old, old, 4]):
            with self.assertRaises(ValueError):
                counted(name, bad)
        for text in (
            "def f(x):\n    return x.m # x.m",
            "def f(x):\n    return x.m, x.me",
            "def f(x):\n    return x.m,lambda x:x.m",
        ):
            with self.assertRaises(ValueError):
                counted(snippet(text, "f"), ["x.m", "x.n", 2])

    def test_count_restricted_to_declared_format(self):
        from bench.checked_edits.counted import parse, spec

        s = spec("status", {})[0]
        triple = ['"waiting"', '"done"', 3]
        ans = dump([triple])
        self.assertIsNone(parse("status", s, "unique", ans)[1])
        self.assertIsNone(parse("status", s, "counted", dump([triple, triple]))[1])
        kind, body = parse("status", s, "counted", ans)
        self.assertEqual(kind, "counted")
        # A correct count can still give the wrong behavior in the other branch.
        self.assertEqual(body.count('"done"'), 3)

    def test_contrast_balance_and_new_probes(self):
        from bench.checked_edits import contrast as c

        refs = references()
        c.validate_probes(refs)
        plan = list(c.schedule(refs))
        self.assertEqual(len(plan), 36)
        for m in p.MODELS:
            styles = [x["style"] for x, _ in plan if x["model"] == m]
            self.assertCountEqual([tuple(styles[i : i + 3]) for i in range(0, 18, 3)], c.ORDER)
        for meta, parts in plan:
            k = meta["key"]
            if meta["style"] == "original":
                self.assertEqual(parts, p.message(k, "trim", refs[k]))
            self.assertTrue(all(q not in parts[2] for q in c.probes()[k]))


class NumberedPreviewTests(unittest.TestCase):
    def test_numbered_address_is_visible_and_bound(self):
        from bench.checked_edits.preview import prepare, preview

        src = 'def f(x):\n    "Use x"\n    y=x\n    # leave alone\n    return y\n'
        request, _ = prepare(src, "f", "trim")
        self.assertEqual(request["source"], "1|def f(x):\n3|    y=x\n5|    return y")
        key = request["binding"]
        self.assertNotEqual(key, prepare(src, "f")[0]["binding"])
        reply = dump([["3", "    y=2*x"]])
        out = preview(src, "f", key, reply, "trim")
        self.assertIn("+    y=2*x", out["diff"])
        self.assertIn("# leave alone", out["diff"])
        with self.assertRaisesRegex(ValueError, "stale"):
            preview(src, "f", key, reply)
        for i in (0, 1, 2, 4, 6, "03", True, 3.0, ["5"]):
            with self.assertRaises(ValueError):
                preview(src, "f", key, dump([[i, "    return None"]]), "trim")
        with self.assertRaises(ValueError):
            preview(src, "f", key, dump([["3", "    pass"], [3, "    pass"]]), "trim")

    def test_replay_all_trimmed_diffs(self):
        import difflib

        from bench.checked_edits.latency import fixture
        from bench.checked_edits.preview import prepare, preview
        from bench.checked_edits.sources import OUT
        from bench.checked_edits.trial import records

        n = 0
        for row in records(OUT / "live.jsonl"):
            if row["view"] != "trim":
                continue
            n += 1
            key = row["task"]
            source, name, header = fixture(key)
            pad = "\n" * (p.PINS[key]["before"]["start"] - 1 - header.count("\n"))
            source = pad + source
            msg, _ = prepare(source, name, "trim")
            self.assertEqual(msg["source"], p.view(key, "trim"))
            result = preview(source, name, msg["binding"], row["reply"], "trim")
            after = pad + header + p.decode(key, "trim", row["reply"])[0] + "\n"
            self.assertEqual(
                result["diff"],
                "\n".join(
                    difflib.unified_diff(
                        source.splitlines(),
                        after.splitlines(),
                        fromfile="before",
                        tofile="preview",
                        lineterm="",
                    )
                ),
            )
        self.assertEqual(n, 48)
