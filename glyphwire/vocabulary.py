"""Allocate new file or item handles before disclosing any bindings."""

from collections.abc import Callable, Iterable
from string import ascii_uppercase

from .actions import LETTER


def one_token_ids(operation: str, *counts: Callable[[str], int]) -> str:
    """Find IDs whose complete opcode + ID is one isolated token for every counter.

    Never reassign existing IDs. In-prompt boundaries and chat wrappers still matter.
    """
    if type(operation) is not str or operation not in (
        "read",
        "search",
        "patch",
        "test",
        "finding",
        "choose",
    ):
        raise ValueError("choose an operation that takes an ID")
    if not counts:
        raise ValueError("at least one token counter is required")
    return "".join(
        ref
        for ref in ascii_uppercase
        if all(count(LETTER[operation] + ref) == 1 for count in counts)
    )


def bind(items: Iterable[str], ids: str) -> dict[str, str]:
    """Assign a fresh registry in input order. Never truncate or silently reuse IDs."""
    if (
        type(ids) is not str
        or not 1 <= len(ids) <= 26
        or len(set(ids)) != len(ids)
        or not set(ids) <= set(ascii_uppercase)
    ):
        raise ValueError("expected a nonempty sequence of unique ASCII handles")
    if isinstance(items, (str, bytes)):
        raise ValueError("expected a sequence of labels")
    mapping = {}
    for index, item in enumerate(items):
        if index >= len(ids):
            raise ValueError("not enough handles for this request")
        if type(item) is not str or not item.strip() or item in mapping.values():
            raise ValueError("labels must be distinct, nonempty strings")
        mapping[ids[index]] = item
    if not mapping:
        raise ValueError("missing items")
    return mapping
