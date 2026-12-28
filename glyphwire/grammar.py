"""Generate llama.cpp GBNF from a trusted, finite capability list."""

from ._json import dump
from .actions import Action, encode


def grammar(offers: list[Action]) -> str:
    """Keep the strict Offers check after decoding, even with masked generation."""
    if not 1 <= len(offers) <= 256:
        raise ValueError("expected 1 to 256 offers")
    literals = [dump(encode(a)) for a in offers]
    if sum(map(len, literals)) > 65536 or len(set(literals)) != len(literals):
        raise ValueError("invalid or excessive offers")
    return "root ::= " + " | ".join(literals)
