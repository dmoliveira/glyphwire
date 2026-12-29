"""A typed edit slot for one simple return expression. No execution or file I/O."""

import operator
import re
from dataclasses import dataclass

from ._json import MAX_INT, check_text, dump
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
FUNCTIONS = {
    ">=": operator.ge,
    "<=": operator.le,
    ">": operator.gt,
    "<": operator.lt,
    "==": operator.eq,
    "!=": operator.ne,
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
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
    """A host-selected, immutable snapshot. A model sends a typed expression or suffix."""

    source: str
    ref: str
    line: int

    def __post_init__(self):
        Action("finding", self.ref, self.line)
        lines = _spans(self.source)
        if self.line > len(lines) or not EXPRESSION.fullmatch(lines[self.line - 1].rstrip("\r\n")):
            raise ValueError("line is outside the supported expression subset")
        check_text(lines[self.line - 1].rstrip("\r\n"), 4096)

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

    def request(self, instruction: str) -> dict:
        """Build the expression experiment's two messages and llama.cpp grammar."""
        check_text(instruction)
        if not instruction.strip():
            raise ValueError("missing task")
        var = self.variable
        prompt = (
            f"Change only the operator and integer in {var} OP N. Operators: {' '.join(CODES)}. "
            "N is 0 to 999. If impossible, reply STOP. Otherwise reply only in this format "
            f"(example for adding 3): {var}+3"
        )
        gbnf = (
            f'root ::= {dump(var)} operation number | "STOP"\noperation ::= '
            + " | ".join(dump(op) for op in CODES)
            + '\nnumber ::= "0" | [1-9] [0-9]? [0-9]?'
        )
        source = self.source if self.source.endswith("\n") else self.source + "\n"
        body = f"File {self.ref}, selected line {self.line}:\n{source}{instruction}"
        return {
            "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": body}],
            "grammar": gbnf,
        }

    def checked_preview(self, current: str, reply: str, checks: list) -> str | None:
        """Return a preview only after independent host-supplied input/output checks.

        None means STOP. Reject malformed, stale, unchanged or failing proposals.
        Tests are private host data. They are never provided to the model.
        """
        proposal = self.propose_expression(reply)
        if proposal.op == "hold":
            return None
        text = self.preview(current, proposal)
        if text == current:
            raise ValueError("no change")
        if type(checks) is not list or not 1 <= len(checks) <= 4096:
            raise ValueError("supply 1 to 4096 trusted examples")
        _, _, _, op, _, literal = EXPRESSION.fullmatch(proposal.text).groups()
        for pair in checks:
            if type(pair) not in (tuple, list) or len(pair) != 2:
                raise ValueError("expected an input and output")
            value, expected = pair
            if type(value) is not int or abs(value) > MAX_INT or type(expected) not in (bool, int):
                raise ValueError("expected an integer input and integer or boolean output")
            actual = FUNCTIONS[op](value, int(literal))
            if type(actual) is not type(expected) or actual != expected:
                raise ValueError("proposal failed an independent check")
        return text


def edit_frame(payload, *, review: bool) -> dict:
    """Host-owned JSON envelope for a single edit. A model supplies only reply."""
    fields = {"ref", "source", "line"}
    fields |= {"current", "reply", "checks"} if review else {"request"}
    if type(payload) is not dict or set(payload) != fields:
        raise ValueError("invalid edit envelope")
    slot = EditSlot(payload["source"], payload["ref"], payload["line"])
    if not review:
        return slot.request(payload["request"])
    text = slot.checked_preview(payload["current"], payload["reply"], payload["checks"])
    return {"status": "held"} if text is None else {"status": "preview", "source": text}
