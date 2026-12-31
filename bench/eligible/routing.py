"""Resolve an approved suite request locally. Preserve unknown requests for clarification."""

from glyphwire.read_grammar import ReadGrammar

from .study import candidates

GRAMMAR = ReadGrammar(
    {
        "terms": {
            "verb": ["inspect", "check", "look at", "review"],
            "unit": ["unit tests", "the unit tests", "unit checks", "the unit suite"],
            "roundtrip": [
                "roundtrip tests",
                "the roundtrip tests",
                "roundtrip checks",
                "the roundtrip suite",
            ],
        },
        "rules": [{"match": ["verb", name], "keys": [name]} for name in ("unit", "roundtrip")],
    }
)


def route(text, pages):
    """For a trusted two-suite inspection request, return an action, hold, or clarification."""
    try:
        available = candidates(pages)
        keys = GRAMMAR.keys_for(text)
    except ValueError:
        return "defer"
    if not available:
        return "hold"
    if len(keys) != 1:
        return "clarify"
    return keys[0] if keys[0] in available else "hold"
