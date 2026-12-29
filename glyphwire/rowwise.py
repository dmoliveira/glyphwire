"""Locality-preserving, bounded text formats for repeated rectangular records."""

import re
from itertools import groupby

from ._json import MAX_BYTES, dump, load
from .records import MAX_COLUMNS, MAX_ROWS, _columns

DELIMITERS = (" ", ",", "\t", "|")
FIELD = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_./:+-]*")
RESERVED = ("true", "false", "null")


def _text(v):
    if type(v) in (dict, list):
        raise ValueError("scalar cells required")
    if type(v) is str and WORD.fullmatch(v) and v not in RESERVED:
        return v
    return dump(v)


def _value(s):
    if not s:
        raise ValueError("empty cell")
    if WORD.fullmatch(s) and s not in RESERVED:
        return s
    v = load(s)
    if _text(v) != s:
        raise ValueError("noncanonical cell")
    return v


def _number(s, limit):
    if not (s.isascii() and s.isdecimal() and len(s) <= 4 and str(int(s)) == s and int(s) <= limit):
        raise ValueError("invalid count")
    return int(s)


def row_choices(rows, *, guarded=False):
    """Keep IDs next to their values. Hoist only universally equal columns."""
    if type(rows) is not list or not 2 <= len(rows) <= MAX_ROWS or type(rows[0]) is not dict:
        raise ValueError("expected a table")
    keys = list(rows[0])
    _columns(keys)
    if (
        len(keys) < 2
        or keys[0] != "id"
        or not all(FIELD.fullmatch(k) for k in keys)
        or not all(type(r) is dict and list(r) == keys for r in rows)
    ):
        raise ValueError("expected an ID-first table")
    ids = [r["id"] for r in rows]
    if not all(type(x) is str and x for x in ids) or len(set(ids)) != len(ids):
        raise ValueError("expected unique string identifiers")
    matrix = [[_text(r[k]) for k in keys] for r in rows]
    fixed = {
        i: field[0] for i, field in enumerate(zip(*matrix, strict=True)) if len(set(field)) == 1
    }
    if guarded:
        # Use only the data. Never look at a question or a family name.
        numeric = {
            k
            for k in keys[1:]
            if any(
                type(r[k]) in (int, float)
                or (type(r[k]) is str and r[k].lstrip("+-").replace(".", "", 1).isdecimal())
                for r in rows
            )
        }
        if len(numeric) > 1 or not fixed:
            raise ValueError("keep numeric or fully varying records in their original form")
    # The header count detects missing rows. Zero-based positions recover source key order.
    for sep in DELIMITERS:
        if any(sep in v for row in matrix for v in row):
            continue
        for defaults in [{}, fixed] if fixed else [{}]:
            top = [f"@{len(rows)}", *(f"{i}:{keys[i]}={v}" for i, v in defaults.items())]
            active = [i for i in range(len(keys)) if i not in defaults]
            yield "\n".join(
                [sep.join(top), sep.join(keys[i] for i in active)]
                + [sep.join(r[i] for i in active) for r in matrix]
            )


def restore_rows(text):
    lines = text.split("\n")
    if not 4 <= len(lines) <= MAX_ROWS + 2:
        raise ValueError("invalid table length")
    match = re.match(r"^@(\d{1,4})([ ,\t|]|$)", lines[0])
    if not match or _number(match[1], MAX_ROWS) != len(lines) - 2:
        raise ValueError("row count mismatch")
    sep = match[2] or lines[1][2:3]
    if sep not in DELIMITERS:
        raise ValueError("missing delimiter")
    keys = lines[1].split(sep)
    if keys[0] != "id":
        raise ValueError("expected id")
    fixed = {}
    order = list(keys)
    for item in lines[0].split(sep)[1:]:
        index, colon, assignment = item.partition(":")
        key, equal, cell = assignment.partition("=")
        position = _number(index, MAX_COLUMNS - 1)
        if not colon or not equal or not 0 < position <= len(order) or len(order) >= MAX_COLUMNS:
            raise ValueError("invalid shared field")
        order.insert(position, key)
        fixed[key] = _value(cell)
    _columns(order)
    if not all(FIELD.fullmatch(k) for k in order):
        raise ValueError("invalid column")
    # Bound the expansion before repeating any header or default.
    n = len(lines) - 2
    size = 1 + n * (2 + sum(2 + len(dump(k).encode()) for k in order))
    size += n * sum(len(dump(v).encode()) for v in fixed.values())
    if size > MAX_BYTES:
        raise ValueError("excessive header expansion")
    rows, ids = [], set()
    for line in lines[2:]:
        cells = line.split(sep)
        if len(cells) != len(keys):
            raise ValueError("invalid row width")
        values = {k: _value(v) for k, v in zip(keys, cells, strict=True)}
        size += sum(len(dump(v).encode()) for v in values.values())
        token = values["id"]
        if size > MAX_BYTES or type(token) is not str or not token or token in ids:
            raise ValueError("bad ID or excessive expansion")
        ids.add(token)
        values.update(fixed)
        rows.append({k: values[k] for k in order})
    return dump(rows)


def line_table(raw):
    """A common log skeleton plus space-separated rows, with optional repeat counts."""
    if "*" in raw or "\r" in raw or not raw.endswith("\n"):
        raise ValueError("expected LF-terminated text without asterisks")
    lines = raw[:-1].split("\n")
    if not 2 <= len(lines) <= MAX_ROWS:
        raise ValueError("expected bounded lines")
    unique = [(line, sum(1 for _ in group)) for line, group in groupby(lines)]
    repeat = len(lines) != len(unique)
    parts = [re.split(r"([ =:])", line) for line, _ in unique]
    width = len(parts[0])
    if width > 2 * MAX_COLUMNS or any(len(p) != width for p in parts):
        raise ValueError("irregular log")
    literal, slots = [], []
    for i, values in enumerate(zip(*parts, strict=True)):
        if len(set(values)) == 1:
            literal.append(values[0])
        else:
            if any(not v or not v.isprintable() or " " in v for v in values):
                raise ValueError("expected simple words")
            literal.append("*")
            slots.append(i)
    if not 1 <= len(slots) <= MAX_COLUMNS:
        raise ValueError("invalid width")
    header = f"@{len(lines)} " + ("repeat " if repeat else "once ") + "".join(literal)
    return "\n".join(
        [header]
        + [
            (f"{copies} " if repeat else "") + " ".join(p[i] for i in slots)
            for p, (_, copies) in zip(parts, unique, strict=True)
        ]
    )


def restore_lines(text):
    rows = text.split("\n")
    if not 2 <= len(rows) <= MAX_ROWS + 1 or not rows[0].startswith("@"):
        raise ValueError("expected log rows")
    n, kind, template = rows[0][1:].split(" ", 2)
    n = _number(n, MAX_ROWS)
    slots = template.count("*")
    if n < 2 or kind not in ("repeat", "once") or not 1 <= slots <= MAX_COLUMNS:
        raise ValueError("invalid log header")
    parts = template.split("*")
    size = n * (sum(len(s.encode()) for s in parts) + 1)
    if size > MAX_BYTES:
        raise ValueError("excessive literal expansion")
    result = []
    for row in rows[1:]:
        cells = row.split(" ")
        copies = _number(cells.pop(0), n) if kind == "repeat" else 1
        if copies < 1 or len(cells) != slots or not all(v and v.isprintable() for v in cells):
            raise ValueError("invalid log values")
        n -= copies
        size += copies * sum(len(x.encode()) for x in cells)
        if n < 0 or size > MAX_BYTES:
            raise ValueError("invalid log length")
        record = parts[0] + "".join(v + end for v, end in zip(cells, parts[1:], strict=True))
        result.append((record + "\n") * copies)
    if n:
        raise ValueError("missing log lines")
    return "".join(result)
