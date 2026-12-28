"""Contextual aliases for finite actions. The host owns the current mapping."""

from collections.abc import Iterable
from string import ascii_lowercase

from ._json import dump
from .actions import Action, Offers, encode

SPECIAL = {"hold": "STOP", "done": "OK"}


class Slots:
    """One-shot model output vocabulary. Bind to a single pending request.

    A unique handle in lowercase is its own command in a single-operation context. Disjoint
    alternatives receive additional letters. Reports retain the line for the
    receiving agent. No letter has meaning outside this instance.
    """

    def __init__(self, actions: Iterable[Action]):
        actions = tuple(actions)
        self._offers = Offers(actions)
        if len(set(actions)) != len(actions):
            raise ValueError("duplicate action")
        self._keys = {}
        self._values = {}
        letters = iter(ascii_lowercase)
        used = set()
        for action in actions:
            if action.op in SPECIAL:
                code = SPECIAL[action.op]
            else:
                if action.ref and action.ref.lower() not in used:
                    code = action.ref.lower()
                else:
                    code = next((c for c in letters if c not in used), None)
                if code is None:
                    raise ValueError("at most 26 regular actions per vocabulary")
                used.add(code)
                if action.op == "finding":
                    code += f" {action.line}"
            self._keys[action] = code
            self._values[code] = action

    def code(self, action: Action) -> str:
        return self._keys[action]

    @property
    def gbnf(self):
        return "root ::= " + " | ".join(dump(key) for key in self._values)

    def accept(self, code: str) -> Action:
        proposal = self._values.get(code) if type(code) is str and len(code) <= 32 else None
        return self._offers.accept(encode(proposal) if proposal else "")

    def rows(self) -> list[dict]:
        """Offer a self-contained, host-generated command-to-action dictionary."""
        return [{"reply": code, **action.as_dict()} for code, action in self._values.items()]
