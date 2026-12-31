"""Independent follow-up. Reuse known predicates only inside complete count requests."""

from itertools import product

from bench.coverage.grammar import ADJECTIVES
from bench.repeated.compiled import PREDICATES
from glyphwire.read_grammar import ReadGrammar

from .dispatch import Read, resolve


def compiler():
    terms = {
        "how": ["how many"],
        "verb": ["count", "please count", "can you count", "could you count"],
        "number": [
            "what is the number of",
            "give the number of",
            "show the number of",
            "give me the number of",
        ],
        "amount": ["the", "all", "all the"],
        "jobs": ["jobs"],
        "relative": ["jobs that"],
    }
    rules = []
    for state, adjectives in ADJECTIVES.items():
        adj = "adj_" + state
        pred = "pred_" + state
        terms[adj] = list(adjectives)
        terms[pred] = list(PREDICATES[state])
        for frame in (["how", "jobs", pred], ["how", adj, "jobs"]):
            rules.append(dict(match=frame, keys=[state]))
        for start, amount, end in product(
            ("verb", "number"), ((), ("amount",)), ((adj, "jobs"), ("relative", pred))
        ):
            rules.append(dict(match=[start, *amount, *end], keys=[state]))
    return ReadGrammar(dict(terms=terms, rules=rules))


COUNTS = compiler()


def compose(text):
    old = resolve(text)
    counts = COUNTS.keys_for(text)
    if not counts:
        return old
    read = Read("Count", counts[0])
    if len(counts) != 1 or old not in (None, read):
        return None
    return read
