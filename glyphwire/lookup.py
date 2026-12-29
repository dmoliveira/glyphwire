"""Typed exact matches for read-only table tools. No natural-language parsing."""

from ._json import check_json, dump
from .compact import _parse, compact
from .records import MAX_COLUMNS, MAX_ROWS, Choice
from .rowwise import FIELD


def predicate(where):
    if type(where) is not dict or len(where) != 1:
        raise ValueError("one exact condition required")
    check_json(where)
    key, wanted = next(iter(where.items()))
    if (
        not FIELD.fullmatch(key)
        or type(wanted) not in (str, int, bool)
        or len(dump(where).encode()) > 512
    ):
        raise ValueError("invalid condition")
    return key, wanted


def lookup(rows, where):
    """Return a unique string ID, None if absent, or raise on malformed or ambiguous data."""
    key, wanted = predicate(where)
    if type(rows) is not list or len(rows) > MAX_ROWS:
        raise ValueError("expected a bounded list")
    check_json(rows)
    if not rows:
        return None
    if type(rows[0]) is not dict or len(rows[0]) > MAX_COLUMNS or not {"id", key} <= set(rows[0]):
        raise ValueError("expected id and condition field")
    keys = list(rows[0])
    ids = set()
    hit = None
    for row in rows:
        if type(row) is not dict or list(row) != keys or type(row[key]) is not type(wanted):
            raise ValueError("inconsistent record")
        identity = row["id"]
        if type(identity) is not str or not identity or identity in ids:
            raise ValueError("expected unique nonempty string IDs")
        ids.add(identity)
        if row[key] == wanted:
            if hit is not None:
                raise ValueError("ambiguous result")
            hit = identity
    return hit


def checked_table(raw, where, count, minimum=8):
    """Only change the representation when a typed predicate has one exact match."""
    try:
        found = lookup(_parse(raw), where)
    except ValueError:
        found = None
    if found is None:
        size = count(raw)
        return Choice(raw, size, size, "unsupported")
    return compact(raw, count, minimum, format="rows")
