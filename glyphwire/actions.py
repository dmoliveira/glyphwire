"""Glyphwire v1. Parsing data never grants permission to act."""

import re
from dataclasses import dataclass

from ._json import check_text, dump, load

LETTER = {
    "read": "R",
    "search": "S",
    "patch": "P",
    "test": "T",
    "finding": "F",
    "choose": "C",
    "answer": "A",
    "done": "D",
    "hold": "H",
}
OPS = {letter: op for op, letter in LETTER.items()}
FIELDS = {
    "read": ("ref",),
    "search": ("ref", "text"),
    "patch": ("ref", "line", "text"),
    "test": ("ref",),
    "finding": ("ref", "line"),
    "choose": ("ref",),
    "answer": ("text",),
    "done": (),
    "hold": (),
}
RANGE = ("ref", "start", "end")
LIMIT = 8192
MAX_LINE = 1_000_000


@dataclass(frozen=True, slots=True)
class Action:
    """Typed proposal. A handle always belongs to one host context."""

    op: str
    ref: str | None = None
    line: int | None = None
    text: str | None = None
    start: int | None = None
    end: int | None = None

    @property
    def fields(self):
        if self.op == "read" and self.start is not None:
            return RANGE
        return FIELDS[self.op]

    def __post_init__(self):
        if type(self.op) is not str or self.op not in FIELDS:
            raise ValueError("unknown operation")
        for key in ("ref", "line", "text", "start", "end"):
            value = getattr(self, key)
            if (value is not None) != (key in self.fields):
                raise ValueError("wrong set of fields")
            if value is None:
                continue
            if key == "ref":
                if type(value) is not str or not re.fullmatch("[A-Z]", value):
                    raise ValueError("invalid handle")
            elif key == "text":
                check_text(value, 4096)
                if self.op == "patch" and any(
                    c in value for c in "\r\n\x00\v\f\x1c\x1d\x1e\x85\u2028\u2029"
                ):
                    raise ValueError("patch must replace a single line")
                if self.op == "search" and not value:
                    raise ValueError("empty search")
            elif type(value) is not int or not 1 <= value <= MAX_LINE:
                raise ValueError("invalid line")
        if self.start is not None and self.start > self.end:
            raise ValueError("inverted range")
        check_text(dump(self.as_dict()), LIMIT)

    def as_dict(self):
        return {"op": self.op, **{f: getattr(self, f) for f in self.fields}}

    @classmethod
    def from_dict(cls, value):
        if not isinstance(value, dict) or type(value.get("op")) is not str:
            raise ValueError("expected an action object")
        op = value["op"]
        if op not in FIELDS:
            raise ValueError("unknown operation")
        fields = RANGE if op == "read" and "start" in value else FIELDS[op]
        if set(value) != {"op", *fields} or any(v is None for v in value.values()):
            raise ValueError("missing or extra fields")
        return cls(**value)


def encode(action: Action) -> str:
    head = LETTER[action.op] + (action.ref or "")
    return " ".join([head, *(dump(getattr(action, f)) for f in action.fields if f != "ref")])


def decode(message: str) -> Action:
    """Accept exactly one canonical message. No trimming or error recovery."""
    check_text(message, LIMIT)
    head, sep, tail = message.partition(" ")
    if not re.fullmatch("[A-Z]{1,2}", head) or head[0] not in OPS:
        raise ValueError("invalid opcode")
    op = OPS[head[0]]
    fields = RANGE if op == "read" and sep else FIELDS[op]
    data = {"op": op}
    if len(head) == 2:
        data["ref"] = head[1]
    for f in fields:
        if f == "ref":
            continue
        if f == "text":
            data[f] = load(tail)
        else:
            word, _, tail = tail.partition(" ")
            if not re.fullmatch("[1-9][0-9]{0,6}", word):
                raise ValueError("expected positive line number")
            data[f] = int(word)
    action = Action.from_dict(data)
    if encode(action) != message:
        raise ValueError("noncanonical or trailing data")
    return action


class Offers:
    """Exact allow-list for one response. The host binds it to one request."""

    def __init__(self, actions):
        self._actions = frozenset(actions)
        if not self._actions or not all(type(a) is Action for a in self._actions):
            raise ValueError("offer concrete actions")
        self._used = False

    def accept(self, message: str) -> Action:
        if self._used:
            raise ValueError("offer already consumed")
        self._used = True
        action = decode(message)
        if action not in self._actions:
            raise ValueError("action not offered")
        return action
