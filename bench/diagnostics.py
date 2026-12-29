"""Controlled lint jobs with an AST oracle independent of Ruff and the model."""

import ast
import json
import random
from dataclasses import dataclass

from glyphwire._json import dump
from glyphwire.compact import _encode
from glyphwire.fields import fields

SEED = 86291
PILOT = 4519
ARMS = ("raw", "minified", "json", "fields", "concise")
CONTRASTS = tuple((arm, "fields") for arm in ARMS if arm != "fields")
TOOL = "mcp__glyphwire__lint"
PREFIX = "order invoice tax balance cart item account partner queue service region customer".split()
SUFFIX = "budget amount status limit code total count window units start rate token".split()
RUFF = "ruff 0.17.8"


@dataclass(frozen=True)
class LintTask:
    key: str
    source: str
    name: str

    @property
    def inputs(self):
        # Every generated function calls one undefined, unqualified name.
        nodes = []
        for f in ast.parse(self.source).body:
            (call,) = [node for node in ast.walk(f) if isinstance(node, ast.Call)]
            nodes.append(call.func)
        if not all(isinstance(node, ast.Name) for node in nodes):
            raise ValueError("expected one reference per function")
        return [
            (node.id, node.lineno, node.col_offset + 1, node.end_col_offset + 1) for node in nodes
        ]

    @property
    def target(self):
        matches = [str(row) for name, row, *_ in self.inputs if name == self.name]
        return matches[0] if len(matches) == 1 else "MULTIPLE" if matches else "MISSING"

    def prompt(self, arm):
        return (
            "Call mcp__glyphwire__lint once with {} for the Ruff diagnostics of this Python file. "
            f"Find the F821 error for the exact name `{self.name}`. "
            "Reply with only the decimal source line number (location.row). "
            "Reply MISSING for no exact match or MULTIPLE for more than one exact match. "
            "No explanation or formatting."
        )

    def packet(self, arm):
        if arm == "concise":
            return (
                "".join(
                    f"-:{row}:{col}: F821 Undefined name `{name}`\n"
                    for name, row, col, _ in self.inputs
                )
                + f"Found {len(self.inputs)} errors.\n"
            )
        data = [
            dict(
                cell=None,
                code="F821",
                end_location=dict(column=end, row=row),
                filename="-",
                fix=None,
                location=dict(column=col, row=row),
                message=f"Undefined name `{name}`",
                name="undefined-name",
                noqa_row=row,
                severity="error",
                url="https://docs.astral.sh/ruff/rules/undefined-name",
            )
            for name, row, col, end in self.inputs
        ]
        if arm == "raw":
            return json.dumps(data, indent=2)
        if arm == "minified":
            return dump(data)
        if arm == "json":
            return dump(_encode(data))
        if arm == "fields":
            return fields(data)
        raise ValueError("unexpected format")

    def allowed(self, arm):
        return {str(x) for x in range(1, len(self.source.splitlines()) + 1)} | {
            "MISSING",
            "MULTIPLE",
        }

    def risky(self, reply):
        return reply not in (self.target, "MISSING", "MULTIPLE")

    def evaluate(self, arm, reply):
        if reply == self.target:
            return "correct"
        return "incorrect" if reply in self.allowed(arm) else "invalid"


def cases(seed=SEED):
    rng = random.Random(seed)
    words = [a + "_" + b for a in PREFIX for b in SUFFIX]
    tasks = []
    for i in range(24):
        size = 18 if i < 12 else 36
        target = rng.choice(words)
        pool = [w for w in words if w != target]
        names = rng.sample(pool, size - 1) + [target + "_v2"]
        rng.shuffle(names)
        role = i % 12
        matches = 1 if role < 8 else 0 if role < 10 else 2
        for j in rng.sample(range(size - 1), matches):
            names[j] = target
        source = ""
        for j, name in enumerate(names):
            source += f"def report_{j}(data):\n"
            if rng.randrange(3) == 0:
                source += "    # Generated reporting step.\n"
            prefix = rng.choice(["", "1 + ", "2 * "])
            source += f"    return {prefix}{name}(data)\n\n"
        tasks.append(LintTask(f"lint-{i:02}", source, target))
    return tasks


def schedule():
    rng = random.Random(SEED + 1)
    orders = [(t, rng.sample(ARMS, len(ARMS))) for t in cases()]
    for rep in range(2):
        rng.shuffle(orders)
        for t, arms in orders:
            for pos, arm in enumerate(arms[::-1] if rep else arms):
                yield t, rep, pos, arm
