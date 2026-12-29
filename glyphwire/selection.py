"""Single-operation read-only routing with an explicit choice next to each item."""

from string import ascii_uppercase

from ._json import check_text, dump
from .actions import Action, Offers, encode


class Selection:
    """Bind up to 26 trusted labels to one pending read or choice proposal."""

    def __init__(self, op: str, items: dict[str, str]):
        if op not in ("read", "choose") or type(items) is not dict or not 1 <= len(items) <= 26:
            raise ValueError("expected one supported operation and 1 to 26 items")
        for label in items.values():
            check_text(label, 512)
            if (
                not label.strip()
                or label != label.strip()
                or not label.isprintable()
                or "|" in label
                or label.casefold() == "none of these"
            ):
                raise ValueError("expected a distinct printable description without menu syntax")
        if len(set(items.values())) != len(items):
            raise ValueError("duplicate descriptions")
        self.actions = tuple(Action(op, k) for k in items) + (Action("hold"),)
        self.descriptions = tuple(items.values()) + ("none of these",)
        self._offers = Offers(self.actions)

    def request(self, instruction: str) -> dict:
        return self._render(instruction, encode)

    def instruct(self, instruction: str) -> dict:
        """A prompt-only alternative for clients without a grammar parameter."""
        return self._render(instruction, encode, example=True)

    def _render(self, instruction, show, *, example=False):
        """The experiment changes only the visible command and decoder literals."""
        check_text(instruction)
        if not instruction.strip():
            raise ValueError("empty request")
        labels = [show(a) for a in self.actions]
        menu = "\n".join(
            f"{code} | {name}" for code, name in zip(labels, self.descriptions, strict=True)
        )
        if example:
            # Avoid priming one currently offered item with the example.
            used = {a.ref for a in self.actions}
            unused = next((ref for ref in reversed(ascii_uppercase) if ref not in used), None)
            sample = show(Action(self.actions[0].op, unused)) if unused else labels[-1]
            return {
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Choose the best match.\n" + menu + "\n"
                            f"Return only its code before |, like {sample}. Use {labels[-1]} for no match."
                        ),
                    },
                    {"role": "user", "content": instruction},
                ]
            }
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

    def accept(self, reply: str, *, allow_echo=False) -> Action:
        """Optionally accept an exact, entire offered row as an alternate spelling.

        This never searches for codes in arbitrary text. Use only for trusted,
        read-only menus. Even an invalid echo consumes this offer.
        """
        if allow_echo and type(reply) is str and len(reply) <= 520:
            for action, name in zip(self.actions, self.descriptions, strict=True):
                code = encode(action)
                if reply == f"{code} | {name}":
                    reply = code
                    break
        return self._offers.accept(reply)
