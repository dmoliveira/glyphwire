"""Answer only invariant read-only questions over a caller-owned, complete snapshot."""

import re

from ._json import MAX_BYTES, check_json, check_text, dump, load
from .records import MAX_COLUMNS, MAX_ROWS

_FIELD = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")
_ID = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_./:@+-]{0,127}")
MAX_OPTIONS = 32
MAX_IDS = 128
MAX_KEYS = 32


def defer(reason):
    """A refusal carries no data from the table."""
    return {"status": "defer", "reason": reason}


def _identifier(value):
    return type(value) is int or (type(value) is str and _ID.fullmatch(value) is not None)


def _field(value):
    return type(value) is str and _FIELD.fullmatch(value) is not None


def _predicate(terms):
    if type(terms) is not dict or len(terms) > MAX_OPTIONS:
        raise ValueError("invalid predicate")
    for key, val in terms.items():
        if not _field(key) or type(val) not in (str, int, bool):
            raise ValueError("expected typed equality")
        if type(val) is str and (not val.isprintable() or len(val.encode()) > 256):
            raise ValueError("invalid text")


def _validate(frame, field):
    check_json(frame)
    check_text(dump(frame), MAX_BYTES)
    if type(frame) is not dict or set(frame) != {"rows", "complete", field}:
        raise ValueError("unexpected envelope")
    if type(frame["complete"]) is not bool:
        raise ValueError("expected explicit completeness")
    rows = frame["rows"]
    if type(rows) is not list or not 1 <= len(rows) <= MAX_ROWS:
        raise ValueError("expected nonempty bounded records")
    if any(type(row) is not dict or len(row) > MAX_COLUMNS for row in rows):
        raise ValueError("expected rows")


def _plan(query):
    if (
        type(query) is not dict
        or not {"select", "where"} <= query.keys()
        or query.keys() - {"select", "where", "optional", "mode"}
    ):
        raise ValueError("invalid question")
    key, mode = query["select"], query.get("mode", "one")
    if not _field(key) or mode not in ("one", "set", "count"):
        raise ValueError("unknown field or operation")
    required, optional = query["where"], query.get("optional", {})
    _predicate(required)
    _predicate(optional)
    if not required or required.keys() & optional.keys():
        raise ValueError("expected disjoint conditions")
    return key, mode, required, optional


def _evaluate(rows, plan):
    key, mode, required, optional = plan
    kind = type(rows[0].get(key))
    schema = {k: type(v) for k, v in (required | optional).items()}
    broad, strict = set(), set()
    for row in rows:
        value = row.get(key)
        # Validate the entire materialized input, including rows after a hit.
        if type(value) is not kind or not _identifier(value):
            return defer("schema")
        if any(type(row.get(k)) is not t for k, t in schema.items()):
            return defer("schema")
        if not all(row[k] == v for k, v in required.items()):
            continue
        broad.add(value)
        if all(row[k] == v for k, v in optional.items()):
            strict.add(value)
    # For any subset S of the extra restrictions, strict <= result(S) <= broad.
    if strict != broad:
        return defer("scope")
    if mode == "one":
        if not broad:
            return {"status": "missing"}
        if len(broad) > 1:
            return defer("multiple")
        value = next(iter(broad))
    elif mode == "count":
        value = len(broad)
    else:
        if len(broad) > MAX_IDS:
            return defer("limit")
        value = sorted(broad)
    return {"status": "answer", "value": value}


def checked_read(frame):
    """Return answer, missing or defer. The caller owns intent, IDs and completeness.

    All optional filters may vary independently. Count and set refer to distinct
    projected identifiers. An empty array cannot establish its own schema.
    """
    try:
        _validate(frame, "query")
        plan = _plan(frame["query"])
        if not frame["complete"]:
            return defer("incomplete")
        return _evaluate(frame["rows"], plan)
    except (ValueError, RecursionError):
        return defer("invalid")


class ReadMenu:
    """Immutable results for registered questions. No caller-defined data at invocation."""

    def __init__(self, snapshot):
        _validate(snapshot, "queries")
        choices = snapshot["queries"]
        if type(choices) is not dict or not 1 <= len(choices) <= MAX_KEYS:
            raise ValueError("expected one to 32 registered questions")
        self._answers = {}
        shape = None
        for name, q in choices.items():
            if not _field(name):
                raise ValueError("invalid registered name")
            plan = _plan(q)
            if shape is not None and shape != plan[:2]:
                raise ValueError("expected one identifier field and answer mode")
            shape = plan[:2]
            answer = (
                _evaluate(snapshot["rows"], plan) if snapshot["complete"] else defer("incomplete")
            )
            self._answers[name] = dump(answer)

    @property
    def keys(self):
        return tuple(self._answers)

    def resolve(self, keys):
        """Accept a caller-supplied set only if all its answers agree, including type."""
        if type(keys) not in (list, tuple) or not 1 <= len(keys) <= MAX_KEYS:
            return defer("unbound")
        if any(type(name) is not str or name not in self._answers for name in keys):
            return defer("unbound")
        answers = {self._answers[name] for name in keys}
        if len(answers) != 1:
            return defer("intent")
        return load(answers.pop())
