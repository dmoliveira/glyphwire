"""Compile context-local, finite actions into matching directions and a decoder."""

from dataclasses import dataclass

from .actions import Action, Offers, encode
from .grammar import grammar

LABELS = {
    "read": "Read file",
    "search": "Search",
    "patch": "Replace line",
    "test": "Run suite",
    "finding": "Report file and line",
    "choose": "Choose item",
    "done": "Done",
    "hold": "Hold",
    "answer": "Answer",
}


def menu(actions, render=encode):
    groups = {}
    for action in actions:
        groups.setdefault(LABELS[action.op], []).append(render(action))
    return "Reply with the command only.\n" + "\n".join(
        label + ": " + " | ".join(commands) for label, commands in groups.items()
    )


@dataclass(frozen=True)
class Catalog:
    """Immutable vocabulary. Create a fresh Offers object for each model call."""

    actions: tuple[Action, ...]

    def __post_init__(self):
        if type(self.actions) is not tuple or any(type(a) is not Action for a in self.actions):
            raise ValueError("need a tuple of actions")
        grammar(list(self.actions))

    @property
    def prompt(self):
        return menu(self.actions)

    @property
    def gbnf(self):
        return grammar(list(self.actions))

    def offers(self):
        return Offers(self.actions)
