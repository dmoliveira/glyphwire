import ast
import unittest
from collections import Counter

from bench.typed29 import labels
from bench.typed29.report import group, instrument, score
from bench.typed29.study import TASKS, candidates, dump, identity, jobs, question, resolve


class TypedChecks(unittest.TestCase):
    def test_all_sites(self):
        counts = Counter()
        for t in TASKS.values():
            pool = candidates(t)
            self.assertGreater(len(pool), 1)
            for i, s in enumerate(pool, 1):
                self.assertEqual(labels.select(t, "id", str(i)), [s])
                self.assertIn(s, resolve(t, "typed", dump([s["name"], s["kind"]])))
                self.assertIn(s, resolve(t, "name", dump(s["name"])))
                self.assertIn("trace(isinstance(", instrument(t, s))
                if s["line"] == t["target"]:
                    counts[group(t, s)] += 1
            display = labels.render(t, "id")
            ast.parse(display)
            for n in range(1, len(pool) + 1):
                self.assertEqual(display.count(f"isinstance_{n}("), 1)
            self.assertEqual(
                len(labels.render(t, "sparse").splitlines()), len(t["source"].splitlines())
            )
        self.assertEqual(counts, dict(unique=6, type=9, repeated=3))

    def test_multibyte_and_same_line(self):
        t = dict(
            source='def f(x,y):\n    return "ø" and isinstance(x,int) or isinstance(y,int)', start=3
        )
        self.assertEqual(len(resolve(t, "line", "4")), 2)
        self.assertIn("trace(isinstance(y,int))", instrument(t, candidates(t)[1]))
        self.assertIn("isinstance_2(y,int)", labels.render(t, "id"))
        for bad in ("0", "true", "-1", "3", "1.0", "[]", "oops"):
            self.assertEqual(labels.select(t, "id", bad), [])

    def test_retry_cannot_escape_candidates(self):
        meta = next(a for a, p in jobs(0) if a["task"] == "iteratee" and a["arm"] == "typed")
        t = TASKS[meta["task"]]
        raw = dump(["func", "list"])
        hits = resolve(t, "typed", raw)
        self.assertEqual(len(hits), 2)
        step = dict(steps=[[50, 0]], output=4, seconds=0.2, calls=0)
        row = (
            meta
            | step
            | dict(
                reply=raw,
                retry_binding=identity(question(t, hits)),
                continuation=step | dict(reply="491"),
            )
        )
        self.assertEqual(score(meta, row)["status"], "missing")
        row["continuation"]["reply"] = "498"
        scored = score(meta, row)
        self.assertTrue(scored["passed"])
        self.assertEqual(scored["steps"], [[50, 0], [50, 0]])
        self.assertEqual(scored["output"], 8)
        row.pop("continuation")
        with self.assertRaises(ValueError):
            score(meta, row)

    def test_order(self):
        for m in range(2):
            arms = [meta["arm"] for meta, _ in jobs(m)]
            self.assertEqual(
                set(Counter(zip(arms[::3], arms[1::3], arms[2::3], strict=True)).values()), {3}
            )
            labels_order = [meta["arm"] for meta, _ in labels.jobs(m)]
            self.assertEqual(labels_order[::2].count("id"), 9)

    def test_archive(self):
        import json

        from bench.typed29 import controls, shared
        from bench.typed29.report import OUT, analyze

        for name, result in (
            ("summary", analyze()),
            ("shared/summary", shared.analyze()),
            ("controls", controls.analyze()),
        ):
            self.assertEqual(result, json.loads((OUT / (name + ".json")).read_text()))
