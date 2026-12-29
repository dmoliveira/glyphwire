"""Single-operation read-only routing with an explicit choice next to each item."""

from ._json import check_text, dump
from .actions import Action, Offers, encode


class Selection:
    """Bind up to 26 trusted labels to one pending read or choice proposal."""

    def __init__(self, op: str, items: dict[str, str]):
        if op not in ("read", "choose") or type(items) is not dict or not 1 <= len(items) <= 26:
            raise ValueError("expected one supported operation and 1 to 26 items")
        for label in items.values():
            check_text(label, 512)
            if not label.strip() or len(label.splitlines()) != 1 or not label.isprintable():
                raise ValueError("expected a printable, single-line description")
        if len(set(items.values())) != len(items):
            raise ValueError("duplicate descriptions")
        self.actions = tuple(Action(op, k) for k in items) + (Action("hold"),)
        self.descriptions = tuple(items.values()) + ("none of these",)
        self._offers = Offers(self.actions)

    def request(self, instruction: str) -> dict:
        return self._render(instruction, encode)

    def _render(self, instruction, show):
        """The experiment changes only the visible command and decoder literals."""
        check_text(instruction)
        if not instruction.strip():
            raise ValueError("empty request")
        labels = [show(a) for a in self.actions]
        menu = "\n".join(
            f"{code} | {name}" for code, name in zip(labels, self.descriptions, strict=True)
        )
        return {
            "messages": [
                {
                    "role": "system",
                    "content": "Match the request to one entry. Reply only with the exact command on the left.\n"
                    + menu,
                },
                {"role": "user", "content": instruction},
            ],
            "grammar": "root ::= " + " | ".join(dump(code) for code in labels),
        }

    def accept(self, reply: str) -> Action:
        return self._offers.accept(reply)
