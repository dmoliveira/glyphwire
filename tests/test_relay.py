import unittest
from dataclasses import replace
from itertools import product

from bench.relay import guard, references, report, study, transfer
from bench.relay.checks import exercise
from bench.relay.data import MENU, archives, tasks
from bench.relay.wire import KINDS, Catalog, Receiver, Ticket, exchange, frame, pack, supply, unpack
from glyphwire._json import dump


class Wire(unittest.TestCase):
    def setUp(self):
        self.book = Catalog((("a", "b"), ("a", "b", "c")))
        self.t = Ticket(1, 3, 2, 2)
        self.r = Receiver(1, 3, 2)

    def test_all_layouts(self):
        for vector in product(*self.book.menus):
            for kind in KINDS:
                actual, frames = exchange(Receiver(1, 3, 2), self.t, vector, kind, self.book)
                self.assertEqual(actual, vector)
                self.assertEqual(len(frames), 3 if kind in ("F", "M") else 1)

    def test_zero(self):
        for kind in KINDS:
            self.assertEqual(
                exchange(Receiver(0, 0), Ticket(0, 0, 0, 0), (), kind, study.BOOK)[0], ()
            )

    def test_bounds(self):
        for n in (True, -1, 257, 1.0, None):
            with self.assertRaises(ValueError):
                Ticket(1, 1, 1, n)
        for menus in ((), ((),), (("a", "a"),), (["x"],), (("x" * 129,),), ((None,),)):
            with self.assertRaises(ValueError):
                Catalog(menus)
        for values in (("a",), ("a", "d"), ("a", True)):
            with self.assertRaises(ValueError):
                pack(self.t, values, "M", self.book)

    def test_exact_width(self):
        book = Catalog((tuple(str(i) for i in range(12)),))
        msg = pack(self.t, ("0", "10"), "F", book)
        self.assertEqual(unpack(self.t, msg)[2], "0010")
        for payload in ("010", "00001", "0012", "0-10", "００１０"):
            with self.assertRaises(ValueError):
                self.r.receive(
                    frame(self.t, "F", book.identity, payload), 2, lambda q: supply(self.t, book, q)
                )
            self.assertEqual(self.r.sequence, 2)

    def test_rejection_matrix(self):
        page = tasks()[0][0]
        self.assertEqual(len(exercise(page)), 22)
        self.assertEqual(len(exercise(replace(page, ids=(), labels=()))), 22)

    def test_missing_reply_is_atomic(self):
        msg = pack(self.t, ("b", "c"), "M", self.book)

        def interrupted(_):
            raise TimeoutError

        with self.assertRaises(TimeoutError):
            self.r.receive(msg, 2, interrupted)
        self.assertEqual(self.r.sequence, 2)
        self.assertEqual(len(exchange(self.r, self.t, ("b", "c"), "M", self.book)[1]), 3)

    def test_reentrancy(self):
        msg = pack(self.t, ("a", "b"), "M", self.book)

        def callback(req):
            for f in (lambda: self.r.receive(msg, 2), lambda: self.r.revise(4), self.r.evict):
                with self.assertRaises(ValueError):
                    f()
            return supply(self.t, self.book, req)

        self.assertEqual(self.r.receive(msg, 2, callback), ("a", "b"))

    def test_reorder_after_eviction(self):
        exchange(self.r, self.t, ("a", "b"), "M", self.book)
        self.r.evict()
        next_t = replace(self.t, sequence=3)
        altered = Catalog(tuple(reversed(self.book.menus)))
        with self.assertRaises(ValueError):
            exchange(self.r, next_t, ("a", "b"), "M", altered)
        with self.assertRaises(ValueError):
            self.r.revise(3)
        self.r.revise(4)
        self.assertEqual(
            exchange(self.r, replace(next_t, revision=4), ("a", "b"), "M", altered)[0], ("a", "b")
        )

    def test_noncanonical(self):
        valid = pack(self.t, ("x", "y"), "L")
        for s in (" " + valid, valid + "\n", valid.replace("[1,", "[true,"), valid + "{}"):
            with self.assertRaises(ValueError):
                self.r.receive(s, 2)

    def test_invalid_groups(self):
        for kind, payload in (
            ("G", {"a": [1]}),
            ("G", {"a": [1, 1]}),
            ("G", {"x": [True, 2]}),
            ("G", {"a": [0, 1]}),
            ("X", [2, "a", {"a": [1]}]),
            ("P", [["a", "b"], "0"]),
        ):
            with self.assertRaises(ValueError):
                self.r.receive(frame(self.t, kind, 0, payload), 2)


class RelayStudy(unittest.TestCase):
    def test_archive(self):
        pages = [p for group in archives().values() for p in group]
        self.assertEqual((len(pages), sum(len(p.ids) for p in pages)), (180, 2124))
        self.assertEqual(len(set(p.run for p in pages)), 180)
        self.assertFalse({p.run for p, _ in tasks()} & {p.run for p, _ in references.cases()})
        for experiment in (study, references):
            plans = list(experiment.schedule())
            self.assertEqual(len(plans), 72)
            self.assertEqual(len({tuple(sorted(p.items())) for p, _ in plans}), 72)

    def test_answers(self):
        for bad in ("null", "[1,1]", "[true]", "[1.0]", "[1,3,2]", "[4]", "[0]", "1"):
            self.assertIsNone(report.decode(bad, 3))
        self.assertEqual(report.decode("[]", 0), [])
        self.assertEqual(report.decode("[1,3]", 3), [1, 3])

    def test_bound(self):
        page, rule = references.cases()[0]
        bound = guard.Bound(page, rule, "letters")
        self.assertEqual(bound.finish("A")["status"], "defer")
        self.assertEqual(bound.finish("B")["reason"], "used")
        self.assertEqual(guard.Bound(page, rule, "letters").finish("B")["status"], "answer")
        for invalid in ("AA", "ABX", "A B", "-A", ""):
            self.assertIsNone(references.resolve(page, "letters", invalid))
        for invalid in ('["failure","failure"]', '["other"]', '["success",[]]', "{}"):
            self.assertIsNone(references.resolve(page, "words", invalid))
        with self.assertRaises(ValueError):
            guard.Bound(page, "first_failed_row", "letters")

    def test_complements_and_ties(self):
        for page, rule in references.cases():
            self.assertEqual(guard.positions(page, rule), references.oracle(page, rule))
        page = references.cases()[3][0]
        self.assertEqual(guard.positions(page, "smallest"), [1, page.labels.index("skipped") + 1])

    def test_tampering(self):
        p, page = next(study.schedule())
        text, frames = study.provide(page, p["arm"])
        entry = dict(
            seconds=0, frames=1, hash=study.fingerprint(page, p["target"], p["arm"], text, frames)
        )
        row = dict(
            **p,
            steps=[[1, 0], [2, 0]],
            seconds=1,
            elapsed=2,
            calls=1,
            output=2,
            trace=[entry],
            reply=dump(page.answer(p["target"])),
        )
        self.assertTrue(report.score(row, p, page)["passed"])
        for edit in (
            dict(trace=[]),
            dict(steps=[[1, 0]]),
            dict(model="other"),
            dict(trace=[entry | {"hash": "bad"}]),
        ):
            with self.assertRaises(ValueError):
                report.score(row | edit, p, page)
        with self.assertRaises(ValueError):
            report.analyze("")

    def test_transfer_rule(self):
        self.assertEqual(transfer.select(["success"] * 8 + ["failure"] * 8), "groups")
        self.assertEqual(transfer.select(["success"] * 9), "default")
        self.assertEqual(transfer.select([]), "groups")
        self.assertEqual(transfer.validate(dict(jobs=[], total=1)), "incomplete")
        r = dict(run=1, attempt=1, total=1, jobs=[[7, 1, 1, "completed", MENU[0]]])
        self.assertIsNone(transfer.validate(r))
        self.assertEqual(transfer.validate(r | dict(attempt=2)), "identity")
        self.assertEqual(
            transfer.validate(r | dict(jobs=[[7, 1, 1, "completed", None]])), "unknown"
        )


class Handoff(unittest.TestCase):
    def test_delivery(self):
        from bench.relay.handoff import prepare, schedule

        seen = set()
        for p, page, r in schedule():
            self.assertNotEqual(p["model"], p["recipient"])
            seen.add((p["task"], p["model"], p["arm"]))
            prompt = prepare(p, page, r)
            self.assertNotIn(str(page.run), prompt)
            self.assertTrue(all(str(jid) not in prompt for jid in page.ids))
        self.assertEqual(len(seen), 48)

    def test_wrong_producer(self):
        from bench.relay.handoff import prepare, schedule

        p, page, r = next(schedule())
        for change in (
            dict(model=p["recipient"]),
            dict(reply="[]"),
            dict(task="wrong"),
            dict(calls=0),
        ):
            with self.assertRaises(ValueError):
                prepare(p, page, r | change)

    def test_receiver_output(self):
        from bench.relay.chain import parse

        self.assertEqual(parse('[0,0,"none"]'), [0, 0, "none"])
        for s in (
            "[3,1]",
            '[3,4,"skipped"]',
            '[false,0,"none"]',
            '[0,0,"other"]',
            '[4,null,"success"]',
        ):
            self.assertIsNone(parse(s))

    def test_selection(self):
        from bench.relay.handoff import expected

        page = references.cases()[0][0]
        self.assertEqual(expected(page, "largest"), [23, 23, "failure"])
        self.assertEqual(expected(page, "two"), [0, 0, "none"])
