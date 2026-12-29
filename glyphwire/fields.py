"""An opt-in, uniform table of nested records. Preserve the original field order."""

import re

from ._json import MAX_BYTES, check_text, dump
from .records import MAX_COLUMNS, MAX_ROWS, _columns

NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9-]{0,63}")
DEPTH = 4


def _parts(path):
    if type(path) is not str or len(path) > DEPTH * 65:
        raise ValueError("invalid field path")
    parts = path.split(".")
    if len(parts) > DEPTH or any(not NAME.fullmatch(part) for part in parts):
        raise ValueError("unsupported field path")
    return parts


def _leaves(row, parent=()):
    if type(row) is not dict or not row or len(parent) >= DEPTH:
        raise ValueError("expected a nonempty object within the nesting limit")
    for key, value in row.items():
        if type(key) is not str or not NAME.fullmatch(key):
            raise ValueError("expected plain field names")
        path = (*parent, key)
        if type(value) is dict:
            yield from _leaves(value, path)
        elif type(value) is list:
            raise ValueError("nested arrays are unsupported")
        else:
            yield ".".join(path), value


def fields(records):
    """Keep each varying value beside its row. Hoist only invariant scalars."""
    if type(records) is not list or not 2 <= len(records) <= MAX_ROWS:
        raise ValueError("expected an array of records")
    first = dict(_leaves(records[0]))
    names = list(first)
    _columns(names)
    matrix = [list(first.values())]
    for record in records[1:]:
        current = dict(_leaves(record))
        if list(current) != names:
            raise ValueError("field shape or order changed")
        matrix.append(list(current.values()))
    # Python equality conflates True, 1 and 1.0. Compare JSON spellings instead.
    fixed = {}
    positions = []
    variable = []
    for i, values in enumerate(zip(*matrix, strict=True)):
        literal = dump(values[0])
        if all(dump(v) == literal for v in values[1:]):
            fixed[names[i]] = values[0]
            positions.append(i)
        else:
            variable.append(i)
    if not fixed or not variable:
        raise ValueError("need both shared and changing fields")
    return dump(
        {
            "shared": fixed,
            "columns": [names[i] for i in variable],
            "rows": [[row[i] for i in variable] for row in matrix],
            "shared_at": positions,
        }
    )


def _record(paths, values):
    record = {}
    for parts, value in zip(paths, values, strict=True):
        if type(value) in (list, dict):
            raise ValueError("expected scalar values")
        child = record
        for name in parts[:-1]:
            child = child.setdefault(name, {})
            if type(child) is not dict:
                raise ValueError("field path collision")
        if parts[-1] in child:
            raise ValueError("duplicate or overlapping field")
        child[parts[-1]] = value
    return record


def restore_fields(packet):
    """Recover canonical JSON. The caller chooses this decoder using trusted mode metadata."""
    if type(packet) is not dict or list(packet) != ["shared", "columns", "rows", "shared_at"]:
        raise ValueError("invalid field table")
    fixed, columns, rows, positions = packet.values()
    _columns(columns)
    if (
        type(fixed) is not dict
        or not fixed
        or len(fixed) + len(columns) > MAX_COLUMNS
        or type(positions) is not list
        or len(positions) != len(fixed)
        or not all(type(i) is int and 0 <= i < len(fixed) + len(columns) for i in positions)
        or sorted(set(positions)) != positions
        or type(rows) is not list
        or not 2 <= len(rows) <= MAX_ROWS
    ):
        raise ValueError("invalid field layout")
    names = columns.copy()
    for i, name in zip(positions, fixed, strict=True):
        names.insert(i, name)
    _columns(names)
    paths = [_parts(name) for name in names]
    # Bound expansion before copying long constants or many repeated keys.
    constants = [0] * len(columns)
    for i, value in zip(positions, fixed.values(), strict=True):
        constants.insert(i, value)
    template = _record(paths, constants)
    if [key for key, _ in _leaves(template)] != names:
        raise ValueError("noncontiguous field order")
    if 1 + (1 + len(dump(template).encode())) * len(rows) > MAX_BYTES:
        raise ValueError("excessive field expansion")
    size = 1
    pieces = []
    for row in rows:
        if type(row) is not list or len(row) != len(columns):
            raise ValueError("wrong field count")
        values = row.copy()
        for i, value in zip(positions, fixed.values(), strict=True):
            values.insert(i, value)
        part = dump(_record(paths, values))
        size += len(part.encode()) + 1
        if size > MAX_BYTES:
            raise ValueError("excessive field expansion")
        pieces.append(part)
    # Reject an alternative representation of the same constant columns.
    for col in zip(*rows, strict=True):
        if all(dump(v) == dump(col[0]) for v in col[1:]):
            raise ValueError("constant column must be shared")
    raw = "[" + ",".join(pieces) + "]"
    check_text(raw)
    return raw
