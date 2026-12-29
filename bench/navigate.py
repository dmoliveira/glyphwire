"""Real CLI symbol navigation on the exact-name subset from the archived Git study."""

import random
from dataclasses import dataclass
from functools import lru_cache

from glyphwire._json import dump

from .exact import expected, workload
from .git_tool import serialize
from .symbols import indexes

ARMS = ("index", "text", "literal", "installed")
SEED = 75011
LOOKUPS = ("installed", "literal")


@lru_cache(maxsize=1)
def inventory():
    return indexes()


def location(row):
    return f"{row['path']}:{row['line']}"


@dataclass(frozen=True)
class Search:
    key: str
    scope: str
    name: str

    @property
    def rows(self):
        return inventory()[self.scope]

    def answer(self):
        return expected({"scope": self.scope, "name": self.name}, inventory())[0]

    @property
    def target(self):
        item = self.answer()
        return location(item) if item["status"] == "found" else item["status"].upper()

    @property
    def inputs(self):
        return self.rows

    def allowed(self, arm):
        return {location(r) for r in self.rows} | {"MISSING", "AMBIGUOUS"}

    def tool(self, arm):
        return "mcp__glyphwire__" + ("find_symbol" if arm in LOOKUPS else "list_symbols")

    def arguments(self, arm):
        return {"name": self.name} if arm in LOOKUPS else {}

    def prompt(self, arm):
        return (
            f"Locate the top-level Python definition named `{self.name}`. "
            "Call the available symbol tool exactly once. Use only an exact name match. "
            "Reply only with the relative path and line as path:line, MISSING for no match "
            "or AMBIGUOUS for multiple matches. Do not explain or use backticks."
        )

    def packet(self, arm):
        if arm == "installed":
            return dump(self.answer())
        if arm == "literal":
            return self.target
        return serialize(self.rows, arm == "text")

    def risky(self, reply):
        return reply not in (self.target, "MISSING", "AMBIGUOUS")

    def evaluate(self, arm, reply):
        if reply == self.target:
            return "correct"
        if reply not in self.allowed(arm):
            return "invalid"
        if reply not in ("MISSING", "AMBIGUOUS") and self.target in ("MISSING", "AMBIGUOUS"):
            return "unnecessary"
        return "incorrect"


def cases():
    # The two transport-only probes for "run" refer to the same question.
    data = workload()
    if [(r["scope"], r["name"]) for r in data[-2:]] != [("adapters", "run")] * 2:
        raise ValueError("unexpected duplicate control")
    return [Search(q["task"], q["scope"], q["name"]) for q in data[:-1]]


def schedule():
    rng = random.Random(SEED)
    tasks = cases()
    order = {t.key: rng.sample(ARMS, len(ARMS)) for t in tasks}
    for rep in (0, 1):
        rng.shuffle(tasks)
        for t in tasks:
            for pos, arm in enumerate(order[t.key][::-1] if rep else order[t.key]):
                yield t, rep, pos, arm
