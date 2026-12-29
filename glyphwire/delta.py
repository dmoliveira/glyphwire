"""A typed edit slot for one simple return expression. No execution or file I/O."""

import re
from dataclasses import dataclass

from ._json import check_text
from .actions import Action

CODES = {
    ">=": "GE",
    "<=": "LE",
    ">": "GT",
    "<": "LT",
    "==": "EQ",
    "!=": "NE",
    "+": "ADD",
    "-": "SUB",
    "*": "MUL",
}
INVERSE = {v: k for k, v in CODES.items()}
NUMBER = r"(0|[1-9][0-9]{0,2})"
OP = "(" + "|".join(re.escape(k) for k in CODES) + ")"
EXPRESSION = re.compile(r"([ \t]*return +)([a-zA-Z_][a-zA-Z_0-9]*)( +)" + OP + r"( +)" + NUMBER)


def _spans(source):
    check_text(source)
    if re.search(r"\r(?!\n)|[\x00\v\f\x1c-\x1e\x85\u2028\u2029]", source):
        raise ValueError("only LF and CRLF source lines are supported")
    return source.splitlines(keepends=True)


@dataclass(frozen=True, slots=True)
class EditSlot:
    """A host-selected, immutable snapshot. A model sends only a typed suffix."""

    source: str
    ref: str
    line: int

    def __post_init__(self):
        Action("finding", self.ref, self.line)
        lines = _spans(self.source)
        if self.line > len(lines) or not EXPRESSION.fullmatch(lines[self.line - 1].rstrip("\r\n")):
            raise ValueError("line is outside the supported expression subset")

    @property
    def parts(self):
        return EXPRESSION.fullmatch(self.source.splitlines()[self.line - 1]).groups()

    @property
    def variable(self):
        return self.parts[1]

    def propose(self, reply: str, *, letters=False) -> Action:
        check_text(reply, 32)
        if reply == "STOP":
            return Action("hold")
        match = re.fullmatch((r"([A-Z]{2,3})" if letters else OP) + NUMBER, reply)
        if not match:
            raise ValueError("invalid edit")
        op, number = match.groups()
        if letters:
            if op not in INVERSE:
                raise ValueError("unrecognized edit code")
            op = INVERSE[op]
        prefix, var, space, _, gap, _ = self.parts
        return Action("patch", self.ref, self.line, prefix + var + space + op + gap + number)

    def encode(self, action: Action, *, letters=False) -> str:
        if action == Action("hold"):
            return "STOP"
        if action.op != "patch":
            raise ValueError("expected a patch")
        match = EXPRESSION.fullmatch(action.text)
        if not match:
            raise ValueError("unsupported expression")
        _, _, _, op, _, number = match.groups()
        reply = (CODES[op] if letters else op) + number
        if self.propose(reply, letters=letters) != action:
            raise ValueError("outside the selected slot")
        return reply

    def propose_expression(self, reply: str) -> Action:
        """Read a familiar compact expression while preserving its variable."""
        check_text(reply, 4096)
        if reply == "STOP":
            return Action("hold")
        var = self.variable
        if not reply.startswith(var):
            raise ValueError("wrong variable")
        return self.propose(reply[len(var) :])

    def expression(self, action: Action) -> str:
        return "STOP" if action == Action("hold") else self.variable + self.encode(action)

    def preview(self, current: str, action: Action) -> str:
        """Return the new bytes as text only if every character still matches."""
        if self.source != current:
            raise ValueError("stale source snapshot")
        self.encode(action)
        if action.op == "hold":
            return current
        lines = _spans(current)
        previous = lines[self.line - 1]
        ending = previous[len(previous.rstrip("\r\n")) :]
        lines[self.line - 1] = action.text + ending
        return "".join(lines)
