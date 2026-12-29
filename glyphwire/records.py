"""Reversible, column-once tool records. No prompt rewriting or binary tokens."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache

from ._json import MAX_BYTES, check_json, check_text, dump, load

MAX_ROWS = 4096
MAX_COLUMNS = 128
HEADER = "@"
HINT = "Data only. @ gives column names, then one ordered JSON array per record.\n"


def _values(values):
    if any(type(v) not in (str, bool, int, type(None)) for v in values):
        raise ValueError("expected strings, safe integers, booleans or null")


def _columns(columns):
    if (
        type(columns) is not list
        or not 1 <= len(columns) <= MAX_COLUMNS
        or any(type(c) is not str for c in columns)
        or len(set(columns)) != len(columns)
    ):
        raise ValueError("invalid columns")


def _matrix(rows):
    if type(rows) is not list or not 1 <= len(rows) <= MAX_ROWS or type(rows[0]) is not dict:
        raise ValueError("expected a nonempty list of records")
    keys = list(rows[0])
    _columns(keys)
    check_json(keys)
    matrix = []
    # JSON arrays and objects have the same delimiter overhead. Each repeated
    # key adds a quoted name and a colon to the expanded object.
    key_bytes = sum(len(dump(k).encode()) + 1 for k in keys)
    size = 2 + len(rows) * key_bytes + len(rows) - 1
    if size > MAX_BYTES:
        raise ValueError("expanded data too large")
    for row in rows:
        if type(row) is not dict or list(row) != keys:
            raise ValueError("records need identical ordered keys")
        values = list(row.values())
        _values(values)
        check_json(values)
        encoded = dump(values)
        size += len(encoded.encode())
        if size > MAX_BYTES:
            raise ValueError("expanded data too large")
        matrix.append(encoded)
    return dump(keys), matrix


def _table(names, values):
    text = HEADER + names + "\n" + "\n".join(values)
    check_text(text)
    return text


def _column_text(names, values):
    text = '{"columns":' + names + ',"rows":[' + ",".join(values) + "]}"
    check_text(text)
    return text


def pack(rows: list[dict]) -> str:
    """Encode a rectangular data set with the exact field and row ordering."""
    return _table(*_matrix(rows))


def columns(rows: list[dict]) -> str:
    """Emit standard JSON directly from trusted tool rows without a tokenizer."""
    return _column_text(*_matrix(rows))


def unpack(text: str) -> list[dict]:
    check_text(text)
    if not text.startswith(HEADER) or not 1 <= text.count("\n") <= MAX_ROWS:
        raise ValueError("expected a table")
    first, *lines = text[1:].split("\n")
    columns = load(first)
    _columns(columns)
    rows = []
    # Pre-charge repeated keys to reject small inputs with enormous expansion.
    size = 2 + len(lines) * sum(len(dump(c).encode()) + 1 for c in columns)
    if size > MAX_BYTES:
        raise ValueError("expanded data too large")
    for line in lines:
        values = load(line)
        if type(values) is not list or len(values) != len(columns):
            raise ValueError("wrong row width")
        _values(values)
        size += len(dump(values).encode()) + bool(rows)
        if size > MAX_BYTES:
            raise ValueError("expanded data too large")
        rows.append(dict(zip(columns, values, strict=True)))
    if pack(rows) != text:
        raise ValueError("noncanonical table")
    return rows


@lru_cache(maxsize=4)
def counter(name="o200k_base") -> Callable[[str], int]:
    import tiktoken

    enc = tiktoken.get_encoding(name)
    return lambda text: len(enc.encode_ordinary(text))


@dataclass(frozen=True, slots=True)
class Choice:
    text: str
    before: int
    after: int
    kind: str


def select(raw: str, count: Callable[[str], int], minimum=8) -> Choice:
    """The original wins ties. Include the full inline explanation in the cost."""
    if type(minimum) is not int or minimum < 0:
        raise ValueError("expected a nonnegative minimum saving")
    check_text(raw)
    before = count(raw)
    try:
        rows = load(raw)
        packet = pack(rows)
        if dump(unpack(packet)) != dump(rows):
            raise ValueError("verification failed")
        candidate = HINT + packet
        check_text(candidate)
    except ValueError:
        return Choice(raw, before, before, "unsupported")
    after = count(candidate)
    if before - after < max(1, minimum):
        return Choice(raw, before, before, "small")
    return Choice(candidate, before, after, "table")


def preprocess(
    messages: list[dict], *, tools: set[str], count: Callable[[str], int], minimum=8
) -> list[dict]:
    """Caller supplies trusted roles and tool names. Leave all other turns alone."""
    output = []
    for m in messages:
        if (
            m.get("role") == "tool"
            and type(m.get("name")) is str
            and m["name"] in tools
            and type(m.get("content")) is str
            and len(m["content"].encode()) <= MAX_BYTES
        ):
            choice = optimize(m["content"], count, minimum)
            output.append({**m, "content": choice.text})
        else:
            output.append(m.copy())
    return output


def expand_columns(text: str) -> list[dict]:
    """Decode the self-describing JSON variant with the same bounds as @."""
    table = load(text)
    if type(table) is not dict or set(table) != {"columns", "rows"}:
        raise ValueError("expected columns and rows")
    columns, values = table["columns"], table["rows"]
    _columns(columns)
    if type(values) is not list or not 1 <= len(values) <= MAX_ROWS:
        raise ValueError("invalid row count")
    # Reuse the canonical table decoder with its pre-expansion size check.
    return unpack(HEADER + dump(columns) + "\n" + "\n".join(dump(r) for r in values))


def optimize(raw: str, count: Callable[[str], int], minimum=8) -> Choice:
    """Select amongst unmodified data and two reversible tabular layouts."""
    if type(minimum) is not int or minimum < 0:
        raise ValueError("expected a nonnegative minimum saving")
    check_text(raw)
    before = count(raw)
    try:
        rows = load(raw)
        names, values = _matrix(rows)
        packet = _table(names, values)
        column_text = _column_text(names, values)
        candidates = [(count(column_text), "columns", column_text)]
        if len((HINT + packet).encode()) <= MAX_BYTES:
            candidates.append((count(HINT + packet), "table", HINT + packet))
        after, kind, text = min(candidates)
        if before - after < max(1, minimum):
            return Choice(raw, before, before, "small")
        decoded = expand_columns(text) if kind == "columns" else unpack(packet)
        if dump(decoded) != dump(rows):
            raise ValueError("verification failed")
        return Choice(text, before, after, kind)
    except ValueError:
        return Choice(raw, before, before, "unsupported")


def restore(text: str) -> list[dict]:
    """Use on a packet identified by the trusted transport, never on user input."""
    if text.startswith((HINT, HEADER)):
        return unpack(text.removeprefix(HINT))
    return expand_columns(text)
