"""Choose a last-turn format on labeled development probes. Never retry a hold."""

from dataclasses import dataclass

from glyphwire import ReadReply

PROMPTS = {
    "reference": "Select how the host displays its verified result. Reply A for answer, M for missing, H to hold. One letter only.",
    "echo": "Return the tool letter unchanged. Reply H to hold.",
}
CODES = {"answer": "A", "missing": "M"}


@dataclass(frozen=True)
class Trial:
    key: str
    expected: str
    code: str | None
    tokens: int


def choose(probes):
    """Supply both complete runs on the same trusted, independently labeled development set.

    Raise ValueError on mismatched inputs. Return None if neither format passes.
    Persist a choice only
    for the model, prompt, grammar, tool schema and serving settings tested.
    """
    if type(probes) is not dict or set(probes) != set(PROMPTS):
        raise ValueError("expected both complete runs")
    shared = None
    costs = []
    for method in PROMPTS:
        matched = {}
        total = 0
        correct = True
        for record in probes[method]:
            if (
                not isinstance(record, Trial)
                or type(record.key) is not str
                or not record.key
                or record.key in matched
                or type(record.expected) is not str
                or record.expected not in CODES
                or type(record.tokens) is not int
                or record.tokens < 1
            ):
                raise ValueError("invalid probe")
            matched[record.key] = record.expected
            total += record.tokens
            if type(record.code) is not str or record.code != CODES[record.expected]:
                correct = False
        if set(matched.values()) != set(CODES) or (shared is not None and shared != matched):
            raise ValueError("expected matched probes with positive and negative examples")
        shared = matched
        if correct:
            costs.append((total, method))
    return min(costs)[1] if costs else None


def finish(verified, method, generate):
    """One call on a host-verified answer, with no silent change of format."""
    ticket = ReadReply(verified)
    if ticket.status == "defer" or method is None:
        return ticket.finish("H")
    if type(method) is not str or method not in PROMPTS:
        raise ValueError("unregistered reply format")
    text = ticket.status if method == "reference" else CODES[ticket.status]
    try:
        turn = generate(PROMPTS[method], text, ("A", "M", "H"))
    except (TimeoutError, ConnectionError):
        return ticket.finish(None)
    if type(turn) is not tuple or len(turn) != 2:
        return ticket.finish(None)
    word, reason = turn
    if type(word) is not str or type(reason) is not str or reason != "stop":
        return ticket.finish(None)
    return ticket.finish(word.strip(" \t\r\n"))
