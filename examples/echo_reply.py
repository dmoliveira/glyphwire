"""A small last-turn adapter. Only call this with a trusted, authorized read."""

from glyphwire import ReadReply

PROMPT = "Return the tool letter unchanged. Reply H to hold."
LETTERS = ("A", "M", "H")


def finish(verified, generate):
    """Call a request-local model at most once, if the client requires a turn.

    The callback takes (system instruction, tool text, allowed replies). Bind it to
    this request only. Return (raw text, finish reason) or raise TimeoutError or
    ConnectionError on a failed transport. Never execute returned text.
    """
    reply = ReadReply(verified)
    if reply.status == "defer":
        return reply.finish("H")
    letter = {"answer": "A", "missing": "M"}[reply.status]
    try:
        turn = generate(PROMPT, letter, LETTERS)
    except (ConnectionError, TimeoutError):
        return reply.finish(None)
    if type(turn) is not tuple or len(turn) != 2:
        return reply.finish(None)
    text, reason = turn
    if type(text) is not str or type(reason) is not str or reason != "stop":
        return reply.finish(None)
    return reply.finish(text.strip(" \t\n\r"))


if __name__ == "__main__":
    # Simulated model replies. Substitute the callback in your own host.
    result = {"status": "answer", "value": "N"}
    print(finish(result, lambda prompt, code, choices: (code, "stop")))
    print(finish(result, lambda prompt, code, choices: ("M", "stop")))
