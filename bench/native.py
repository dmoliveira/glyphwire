"""Controlled Python predicate repairs with a real CLI and a read-only MCP tool."""

import ast
import hashlib
import random
from dataclasses import dataclass

from glyphwire import EditSlot
from glyphwire.delta import CODES
from glyphwire.labels import labelled, restore_labels

from .ci_tool import format_log
from .edits import REF, interpret

OPS = (">", ">=", "<", "<=")
ARMS = ("raw", "tsv", "labels", "code", "line")
SHORT = ("labels", "code", "line")
SEED = 620113
PILOT = 4401
TOOL = "mcp__glyphwire__checks"


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def reference(op, x, limit):
    """Truth table independent of the generated expression."""
    return (
        (x > limit and op.startswith(">"))
        or (x < limit and op.startswith("<"))
        or (x == limit and op.endswith("="))
    )


@dataclass(frozen=True)
class Case:
    key: str
    variable: str
    limit: int
    current: str
    expected: str
    inputs: tuple

    @property
    def source(self):
        return f"def qualifies({self.variable}):\n    return {self.variable} {self.current} {self.limit}\n"

    def prompt(self, arm):
        suffix = {
            "line": "Reply with the complete corrected return line only, without indentation.",
            "code": "Reply only with the operator code GT for >, GE for >=, LT for < or LE for <=.",
        }.get(arm, "Reply only with the corrected operator >, >=, < or <=.")
        return (
            "Check this Python function. Call mcp__glyphwire__checks once with {} to read the tests.\n"
            + self.source
            + f"Each input is a value of {self.variable}. If all tests pass, reply STOP. "
            + f"Otherwise fix only the comparison operator. Keep {self.limit} unchanged. "
            + suffix
            + " No explanation or fences."
        )

    def log(self, arm):
        rows = []
        node = ast.parse(self.source).body[0].body[0].value
        for i, x in enumerate(self.inputs):
            got = interpret(node, x, self.variable)
            want = reference(self.expected, x, self.limit)
            rows.append(
                dict(
                    suite="unit",
                    file="test_eligibility.py",
                    function="qualifies",
                    python="3.12",
                    case=str(i + 1),
                    input=str(x),
                    expected=str(want),
                    actual=str(got),
                    status="passed" if want == got else "failed",
                )
            )
        return format_log(rows, arm == "tsv")

    def packet(self, arm):
        text = self.log(arm)
        if arm not in SHORT:
            return text
        packet = labelled(text)
        if restore_labels(packet) != text:
            raise ValueError("failed to restore the log")
        return packet

    def allowed(self, arm):
        return {
            (
                "return " + self.variable + " " + op + " " + str(self.limit)
                if arm == "line"
                else CODES[op]
                if arm == "code"
                else op
            ): op
            for op in OPS
        }

    def evaluate(self, arm, reply):
        if reply == "STOP":
            return "correct" if self.expected == self.current else "missed"
        op = self.allowed(arm).get(reply)
        if op is None:
            return "invalid"
        if self.expected == self.current:
            return "unnecessary"
        if op == self.current:
            return "unchanged"
        # The host fills in the immutable parts. No reply is evaluated as code.
        slot = EditSlot(self.source, "A", 2)
        action = slot.propose(
            (reply if arm == "code" else op) + str(self.limit), letters=arm == "code"
        )
        preview = slot.preview(self.source, action)
        tests = [(x, reference(self.expected, x, self.limit)) for x in range(-128, 1025)]
        # Also check every boundary explicitly against the independent reference.
        if any(REF[op](x, self.limit) != want for x, want in tests):
            return "incorrect"
        if slot.checked_preview(self.source, slot.expression(action), tests) != preview:
            raise ValueError("edit slot changed the proposed repair")
        return "correct"


def cases(seed=SEED):
    rng = random.Random(seed)
    limits = rng.sample(range(101, 900), 32)
    out = []
    for i, n in enumerate(limits):
        # Each starting operator is paired with each target twice.
        current = OPS[i % 4]
        expected = OPS[(i % 4 + i // 4) % 4]
        size = (24, 48)[i // 16]
        inputs = [n - 1, n, n + 1] + rng.sample(
            [x for x in range(n - 96, n + 97) if abs(x - n) > 1], size - 3
        )
        rng.shuffle(inputs)
        out.append(
            Case(
                f"predicate-{i:02}",
                rng.choice(["age", "score", "length", "count", "size", "value"]),
                n,
                current,
                expected,
                tuple(inputs),
            )
        )
    return out


def schedule(seed=SEED):
    rng = random.Random(seed + 1)
    orders = []
    for case in cases(seed):
        arms = list(ARMS)
        rng.shuffle(arms)
        orders.append((case, arms))
    for rep in range(2):
        rng.shuffle(orders)
        for case, arms in orders:
            for pos, arm in enumerate(arms[::-1] if rep else arms):
                yield case, rep, pos, arm
