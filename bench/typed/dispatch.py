"""A small, typed, read-only language. Local authorization is independent of the model."""

from dataclasses import dataclass

from bench.actions_report import CASES
from bench.coverage.grammar import lookup
from bench.job_sets import QUESTIONS
from glyphwire._json import dump
from glyphwire.job_page import GRAMMAR, bound_answer, make_binding

NAMES = {
    "failure": "Failed",
    "success": "Passed",
    "skipped": "Skipped",
    "cancelled": "Canceled",
    "timed_out": "Timeout",
}
HOLD = "Hold"


@dataclass(frozen=True)
class Read:
    mode: str
    state: str

    def text(self, short):
        if self.mode not in ("List", "Count") or self.state not in NAMES:
            raise ValueError("invalid operation")
        predicate = NAMES[self.state]
        return self.mode[0] + predicate[0] if short else self.mode + " " + predicate


def vocabulary(short):
    menu = {}
    for mode in ("List", "Count"):
        for state in NAMES:
            read = Read(mode, state)
            menu[read.text(short)] = read
    menu["H" if short else HOLD] = HOLD
    if len(menu) != 11:
        raise ValueError("ambiguous code")
    return menu


def request(text, short):
    choices = vocabulary(short)
    rule = (
        "For one CI job outcome, reply List for all IDs or Count for a total, "
        "followed by Failed, Passed, Skipped, Canceled or Timeout. "
        "Hold for restrictions, multiple outcomes, actions or anything else. "
    )
    rule += "Use initials." if short else "Use words."
    grammar = "root ::= " + " | ".join(dump(k) for k in choices)
    return (
        [{"role": "system", "content": rule}, {"role": "user", "content": text}],
        grammar,
        choices,
    )


def resolve(text):
    # Exact whole-question matches only. Trust neither a proposal nor a fixture label.
    state = lookup(text)
    keys = GRAMMAR.keys_for(text)
    if state is not None and not any(k.startswith("count_") for k in keys):
        return Read("List", state)
    if state is None and len(keys) == 1 and keys[0].startswith("count_"):
        return Read("Count", keys[0][6:])
    return None


def issue(row, text):
    allowed = resolve(text)
    if allowed is None:
        return None, None
    canonical = QUESTIONS[allowed.state] if allowed.mode == "List" else CASES[allowed.state][0]
    try:
        binding = make_binding(row["run"], row["attempt"], row["response"], canonical)
    except ValueError:
        return allowed, None
    return allowed, binding


def deliver(page, permission, proposal):
    allowed, binding = permission
    if allowed is None or proposal != allowed or binding is None:
        return None
    checked = bound_answer(page, binding["question"], binding["actions"])
    return checked["value"] if checked["status"] == "answer" else None
