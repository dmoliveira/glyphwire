"""Exact candidates for flat keyed records and logs with a shared line shape.

Packets never execute a template. All decoding uses fixed string delimiters.
"""

import re
from collections import Counter

from ._json import MAX_BYTES, dump
from .records import MAX_COLUMNS, MAX_ROWS, _columns


def _scalar(x):
    return x is None or type(x) in (str, int, float, bool)


def _identifiers(ids):
    if (
        type(ids) is not list
        or not 2 <= len(ids) <= MAX_ROWS
        or not all(type(x) is str and 0 < len(x) <= 128 for x in ids)
        or len(set(ids)) != len(ids)
    ):
        raise ValueError("expected unique string identifiers")


def _factor(ids, column, count):
    if not all(_scalar(v) for v in column):
        raise ValueError("only primitive columns can be factored")
    # Compare JSON spellings: true, 1, 1.0 and -0.0 must remain distinct.
    values = [dump(v) for v in column]
    literal, n = Counter(values).most_common(1)[0]
    if n == len(values):
        return column[0]
    if n < 2:
        return column
    other = {ids[i]: column[i] for i, text in enumerate(values) if text != literal}
    sparse = {"default": column[values.index(literal)], "by_id": other}
    return sparse if count(dump(sparse)) < count(dump(column)) else column


def factor(rows, count):
    """ID order, scalar defaults, sparse exceptions, or dense vectors, per field."""
    if type(rows) is not list or not 2 <= len(rows) <= MAX_ROWS or type(rows[0]) is not dict:
        raise ValueError("expected records")
    names = list(rows[0])
    _columns(names)
    if names[0] != "id" or not all(type(r) is dict and list(r) == names for r in rows):
        raise ValueError("expected id first and equal field order")
    ids = [r["id"] for r in rows]
    _identifiers(ids)
    result = {"id": ids}
    for name in names[1:]:
        result[name] = _factor(ids, [r[name] for r in rows], count)
    return dump(result)


def unfactor(packet):
    if type(packet) is not dict or next(iter(packet), None) != "id":
        raise ValueError("missing id vector")
    _columns(list(packet))
    ids = packet["id"]
    _identifiers(ids)
    size = 1 + len(ids) * (2 + len(packet) + sum(len(dump(k).encode()) + 1 for k in packet))
    valid_ids = set(ids)
    values = {}
    for key, field in packet.items():
        if type(field) is list:
            if len(field) != len(ids) or not all(_scalar(v) for v in field):
                raise ValueError("invalid column")
            size += sum(len(dump(v).encode()) for v in field)
            values[key] = field
        elif _scalar(field):
            size += len(dump(field).encode()) * len(ids)
            if size <= MAX_BYTES:
                values[key] = [field] * len(ids)
        else:
            if type(field) is not dict or set(field) != {"default", "by_id"}:
                raise ValueError("invalid descriptor")
            default, diff = field["default"], field["by_id"]
            if (
                not _scalar(default)
                or type(diff) is not dict
                or not diff.keys() <= valid_ids
                or not all(_scalar(x) for x in diff.values())
            ):
                raise ValueError("invalid exceptions")
            size += (len(ids) - len(diff)) * len(dump(default).encode())
            size += sum(len(dump(v).encode()) for v in diff.values())
            if size <= MAX_BYTES:
                values[key] = [diff.get(i, default) for i in ids]
        if size > MAX_BYTES:
            raise ValueError("excessive column expansion")
    return dump([dict(zip(values, row, strict=True)) for row in zip(*values.values(), strict=True)])


def pattern(text):
    """Keep every varying word in place. Include whitespace and endings in the literal."""
    if "{}" in text:
        raise ValueError("ambiguous placeholder")
    lines = text.splitlines(keepends=True)
    if not 2 <= len(lines) <= MAX_ROWS:
        raise ValueError("expected multiple bounded lines")
    tokens = re.compile(r"([\t =,:/]+)")
    parts = [tokens.split(line) for line in lines]
    width = len(parts[0])
    if width > MAX_COLUMNS * 2 or any(len(p) != width for p in parts):
        raise ValueError("irregular lines")
    pieces = []
    slots = []
    for i, field in enumerate(zip(*parts, strict=True)):
        if len(set(field)) == 1:
            pieces.append(field[0])
        else:
            pieces.append("{}")
            slots.append(i)
    if not 1 <= len(slots) <= MAX_COLUMNS:
        raise ValueError("unsupported template width")
    template = "".join(pieces)
    if template.count("{}") != len(slots):
        raise ValueError("ambiguous template")
    return dump({"line": template, "rows": [[p[i] for i in slots] for p in parts]})


def unpattern(packet):
    if type(packet) is not dict or set(packet) != {"line", "rows"}:
        raise ValueError("expected a line template")
    line, rows = packet["line"], packet["rows"]
    if type(line) is not str or type(rows) is not list or not 2 <= len(rows) <= MAX_ROWS:
        raise ValueError("invalid line template")
    parts = line.split("{}")
    slots = len(parts) - 1
    if not 1 <= slots <= MAX_COLUMNS:
        raise ValueError("invalid template width")
    size = sum(len(x.encode()) for x in parts) * len(rows)
    result = []
    for row in rows:
        if type(row) is not list or len(row) != slots or not all(type(v) is str for v in row):
            raise ValueError("invalid template values")
        size += sum(len(x.encode()) for x in row)
        if size > MAX_BYTES:
            raise ValueError("excessive log expansion")
        result.append(parts[0] + "".join(v + tail for v, tail in zip(row, parts[1:], strict=True)))
    return "".join(result)
