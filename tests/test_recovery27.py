import unittest
from unittest.mock import Mock

from bench.evidence.client import Client
from bench.recovery27.study import jobs


def event(turn, total, last):
    def counts(x):
        return dict(inputTokens=x[0], cachedInputTokens=x[1], outputTokens=x[2])

    return dict(
        method="thread/tokenUsage/updated",
        params=dict(
            threadId="id", turnId=turn, tokenUsage=dict(total=counts(total), last=counts(last))
        ),
    )


def end(turn):
    return dict(
        method="turn/completed", params=dict(threadId="id", turn=dict(id=turn, status="completed"))
    )


def client():
    c = Client.__new__(Client)
    c.root = "."
    c.request = Mock(
        side_effect=[
            dict(model="test", isolatedDynamicTools=True, thread=dict(id="id")),
            dict(turn=dict(id="a")),
            dict(turn=dict(id="b")),
            {},
        ]
    )
    c.receive = Mock(
        side_effect=[
            event("a", (10, 0, 3), (10, 0, 3)),
            end("a"),
            event("b", (10, 0, 3), (10, 0, 3)),
            event("b", (40, 5, 7), (30, 5, 4)),
            end("b"),
        ]
    )
    return c


class Recovery(unittest.TestCase):
    def test_continuation_delta(self):
        c = client()
        r = c.session("test", "p", [], "s", "d", None, max_calls=0, followup=lambda _: "fix")
        self.assertEqual((r["steps"], r["output"]), ([[10, 0]], 3))
        v = r["continuation"]
        self.assertEqual((v["steps"], v["output"]), ([[30, 5]], 4))
        self.assertEqual([x.kwargs["threadId"] for x in c.request.call_args_list[1:]], ["id"] * 3)

    def test_finish_on_pass(self):
        c = client()
        r = c.session("test", "p", [], "s", "d", None, max_calls=0, followup=lambda _: None)
        self.assertNotIn("continuation", r)
        self.assertEqual(c.request.call_args_list[-1].args[0], "thread/unsubscribe")
        self.assertEqual(c.request.call_count, 3)

    def test_balanced(self):
        a, b = ([v[-1] for v in jobs(m)] for m in range(2))
        self.assertEqual(sum(a), 6)
        self.assertEqual(a, [not x for x in b])

    def test_archive(self):
        import json

        from bench.recovery27.report import OUT, analyze, scored

        self.assertEqual(analyze(), json.loads((OUT / "summary.json").read_text()))
        data = list(scored(OUT))
        self.assertEqual(len(data), 96)
        for a, b, c, d in zip(*(iter(data),) * 4, strict=True):
            self.assertEqual([r["arm"] for r in (a, b, c, d)], ["short", "fresh", "keep", "rescue"])
            if not b["retry"]:
                for key in ("steps", "output", "seconds", "proposal", "status"):
                    self.assertEqual(b[key], c[key])
                    self.assertEqual(c[key], d[key])
            else:
                self.assertEqual(len(c["sessions"]), 1)
                self.assertEqual(len(b["sessions"]), 2)
                self.assertEqual(b["sessions"][0], d["sessions"][0])
                n = len(b["sessions"][0])
                self.assertEqual(c["steps"][:n], b["sessions"][0])

    def test_diagnostic(self):
        from bench.recovery27.diagnostic import probe
        from bench.recovery27.study import OUT

        probe(OUT)

    def test_reject_changed_feedback(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from bench.recovery27.report import OUT, records

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "rescue.jsonl").write_text("")
            block = json.loads((OUT / "model-0.jsonl").read_text().splitlines()[0])
            block["first"]["feedback"] = "changed"
            (root / "model-0.jsonl").write_text(json.dumps(block) + "\n")
            with self.assertRaisesRegex(ValueError, "feedback"):
                list(records(root))
