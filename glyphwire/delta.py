"""A typed edit slot for one simple return expression. No execution or file I/O."""

import keyword
import operator
import re
from dataclasses import dataclass

from ._json import MAX_INT, check_text, dump
from .actions import Action
from .distinguish import distinguishing_input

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


def _checks(checks):
    if type(checks) is not list or not 1 <= len(checks) <= 4096:
        raise ValueError("supply 1 to 4096 trusted examples")
    out = []
    for pair in checks:
        if type(pair) not in (tuple, list) or len(pair) != 2:
            raise ValueError("expected an input and output")
        value, expected = pair
        if (
            type(value) is not int
            or abs(value) > MAX_INT
            or type(expected) not in (bool, int)
            or abs(expected) > MAX_INT
        ):
            raise ValueError("expected a bounded integer input and integer or boolean output")
        out.append((value, expected))
    return out


def _matches(parts, checks):
    _, _, _, op, _, literal = parts
    fn = FUNCTIONS[op]
    n = int(literal)
    for value, expected in checks:
        actual = fn(value, n)
        if type(actual) is not type(expected) or actual != expected:
            return False
    return True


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
        parts = EXPRESSION.fullmatch(proposal.text).groups()
        if not _matches(parts, _checks(checks)):
            raise ValueError("proposal failed an independent check")
        return text

    def select_preview(self, current: str, choices: list[str], checks: list) -> dict:
        """Check a host-supplied menu without executing code. Never write a change."""
        if type(current) is not str or self.source != current:
            raise ValueError("stale source snapshot")
        if keyword.iskeyword(self.variable):
            raise ValueError("expected a Python variable")
        if type(choices) is not list or not 1 <= len(choices) <= 26:
            raise ValueError("supply 1 to 26 expressions")
        # Validate the entire menu before reporting any success, including a hold.
        menu = {}
        for reply in choices:
            action = self.propose_expression(reply)
            if action.op != "patch" or reply in menu:
                raise ValueError("expected distinct edits, no control words")
            menu[reply] = action
        tests = _checks(checks)
        if _matches(self.parts, tests):
            return {"status": "held"}
        passing = [
            reply
            for reply, action in menu.items()
            if _matches(EXPRESSION.fullmatch(action.text).groups(), tests)
        ]
        if not passing:
            return {"status": "no-match"}
        if len(passing) > 1:
            return {"status": "ambiguous", "matches": len(passing)}
        reply = passing[0]
        # Do not assume the host remembered every possible rule. Ask for
        # evidence, without extending the authorized menu or proposing a rival.
        parts = EXPRESSION.fullmatch(menu[reply].text).groups()
        witness = distinguishing_input(parts[3], int(parts[5]), tests, FUNCTIONS)
        if witness is not None:
            return {"status": "needs-check", "input": witness}
        return {"status": "preview", "reply": reply, "source": self.preview(current, menu[reply])}


def select_frame(payload) -> dict:
    """A trusted host supplies the source, current snapshot, choices and tests."""
    if type(payload) is not dict or set(payload) != {
        "source",
        "ref",
        "line",
        "current",
        "choices",
        "checks",
    }:
        raise ValueError("invalid edit selection")
    slot = EditSlot(payload["source"], payload["ref"], payload["line"])
    return slot.select_preview(payload["current"], payload["choices"], payload["checks"])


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
