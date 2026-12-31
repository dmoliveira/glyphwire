"""Research only. Compile reviewed English job-list patterns, matching the whole request."""

from itertools import product

from bench.repeated.compiled import PREDICATES, SYMBOL, classify
from bench.repeated.shared import LocalBatch, snapshot

ADJECTIVES = {
    "failure": ("failed",),
    "success": ("successful",),
    "skipped": ("skipped",),
    "cancelled": ("cancelled", "canceled"),
    "timed_out": ("timed-out",),
}
VERBS = ("list", "show", "show me", "give", "give me", "return", "get", "provide")
STARTS = ("", "please", "can you", "could you", "could you please")
QUANTIFIERS = ("", "the", "all", "all the")


def patterns():
    # Enumerate the full finite surface language. Each combination has one meaning.
    for state, adjectives in ADJECTIVES.items():
        for adj in adjectives:
            for noun in ("job ids", "jobs"):
                yield f"{adj} {noun}", state
                for verb, amount in product(VERBS, QUANTIFIERS):
                    yield f"{verb} {amount} {adj} {noun}", state
            for head in ("ids for", "ids of", "job ids for", "which ids for"):
                for amount in QUANTIFIERS:
                    yield f"{head} {amount} {adj} jobs", state
            for verb, amount in product(VERBS, QUANTIFIERS):
                yield f"{verb} the ids of {amount} {adj} jobs", state
                yield f"{verb} ids for {amount} {adj} jobs", state
        for condition in PREDICATES[state]:
            for head in ("which jobs", "which job ids"):
                yield f"{head} {condition}", state
            for verb, amount in product(VERBS, QUANTIFIERS):
                for noun in ("jobs", "job ids"):
                    yield f"{verb} {amount} {noun} that {condition}", state


def compile_table():
    table = {}
    for text, state in patterns():
        key = " ".join(text.split())
        if table.setdefault(key, state) != state:
            raise ValueError("conflicting interpretations")
    return table


TABLE = compile_table()


def lookup(question):
    if (
        type(question) is not str
        or not 0 < len(question) <= 1024
        or not question.isascii()
        or not question.isprintable()
    ):
        return None
    text = " ".join(question.lower().split())
    if text.endswith(("?", ".")):
        text = text[:-1]
    hits = set()
    for start in STARTS:
        if start and not text.startswith(start + " "):
            continue
        key = text[len(start) + 1 :] if start else text
        if start and key.split(" ", 1)[0] not in {
            "list",
            "show",
            "get",
            "give",
            "return",
            "provide",
        }:
            continue
        if key in TABLE:
            hits.add(TABLE[key])
    if hits:
        return next(iter(hits)) if len(hits) == 1 else None
    return classify(question)


def route(record, questions, recognizer=lookup):
    """One trusted, in-memory attempt. Unknown or unverifiable items remain holds."""
    if (
        type(questions) is not tuple
        or not 1 <= len(questions) <= 8
        or any(type(q) is not str or len(q) > 1024 for q in questions)
    ):
        raise ValueError("invalid batch")
    states = tuple(recognizer(q) for q in questions)
    if any(s not in SYMBOL for s in states):
        raise ValueError("unknown filter")
    run, attempt = record["run"], record["attempt"]
    try:
        rows = snapshot(run, attempt, record["response"]) if any(states) else ()
    except ValueError:
        states = (None,) * len(states)
        rows = ()
    return LocalBatch(run, attempt, questions, states, rows)
