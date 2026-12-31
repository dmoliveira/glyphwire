"""Amortize a snapshot check within one trusted process. No persistent references."""

from dataclasses import dataclass

from glyphwire.job_page import source

from .compiled import SYMBOL, classify


def snapshot(run, attempt, page):
    rows = source(run, attempt, page)["rows"]
    return tuple(sorted((r["id"], r["conclusion"]) for r in rows))


@dataclass(frozen=True)
class LocalBatch:
    run: int
    attempt: int
    queries: tuple
    states: tuple
    inventory: tuple

    @property
    def vector(self):
        return "".join(SYMBOL[s] for s in self.states)

    def verify(self, vector, queries, page):
        if type(vector) is not str or vector != self.vector or queries != self.queries:
            raise ValueError("changed batch")
        if not self.inventory:
            return [None] * len(self.states)
        current = snapshot(self.run, self.attempt, page)
        if current != self.inventory:
            raise ValueError("changed delivery")
        groups = {}
        for job, conclusion in current:
            groups.setdefault(conclusion, []).append(job)
        return [None if s is None else list(groups.get(s, ())) for s in self.states]


def shared(record, queries):
    if (
        type(queries) is not tuple
        or not 1 <= len(queries) <= 8
        or any(type(q) is not str or len(q) > 1024 for q in queries)
    ):
        raise ValueError("expected a bounded tuple of questions")
    states = tuple(map(classify, queries))
    run, attempt = record["run"], record["attempt"]
    try:
        inventory = snapshot(run, attempt, record["response"]) if any(states) else ()
    except ValueError:
        inventory = ()
        states = (None,) * len(states)
    return LocalBatch(run, attempt, queries, states, inventory)
