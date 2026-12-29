"""Loss-checked compaction for explicit, data-only tool results."""

import json
from collections.abc import Callable
from decimal import Decimal, InvalidOperation
from itertools import groupby

from ._json import MAX_BYTES, check_text, dump, load
from .factor import factor, pattern, unfactor, unpattern
from .fields import fields, restore_fields
from .labels import labelled, restore_labels
from .records import MAX_COLUMNS, MAX_ROWS, Choice, _columns
from .rowwise import line_table, restore_lines, restore_rows, row_choices

FORMATS = ("json", "jsonl", "log", "labels", "fields")
LAB = (
    "keyed",
    "trace",
    "lines",
    "rows",
    "guarded",
)  # Replay only. Never enable on a live tool adapter.
KINDS = (
    "tree",
    "minified",
    "jsonl",
    "runs",
    "keyed",
    "pattern",
    "rows",
    "lines",
    "labels",
    "fields",
)
_TABLE = {"columns", "rows"}


def _parse(text):
    value = load(text)
    # Python floats may round a literal. Never use the rounded value in a rewrite.
    try:
        exact = json.loads(text, parse_float=Decimal)
        if exact != json.loads(dump(value), parse_float=Decimal):
            raise ValueError("inexact JSON number")
    except InvalidOperation as exc:
        raise ValueError("unsupported JSON exponent") from exc
    return value


def _encode(value):
    if type(value) is dict:
        if set(value) == _TABLE:
            raise ValueError("ambiguous existing table")
        return {k: _encode(v) for k, v in value.items()}
    if type(value) is not list:
        return value
    items = [_encode(v) for v in value]
    if 2 <= len(value) <= MAX_ROWS and type(value[0]) is dict:
        names = list(value[0])
        if 0 < len(names) <= MAX_COLUMNS and all(
            type(row) is dict and list(row) == names for row in value
        ):
            return {"columns": names, "rows": [list(r.values()) for r in items]}
    return items


def _decode(value, budget):
    if type(value) is list:
        return [_decode(v, budget) for v in value]
    if type(value) is not dict:
        return value
    if set(value) != _TABLE:
        return {k: _decode(v, budget) for k, v in value.items()}
    names, rows = value["columns"], value["rows"]
    _columns(names)
    if type(rows) is not list or not 2 <= len(rows) <= MAX_ROWS:
        raise ValueError("invalid table")
    # Charge all reconstructed key bytes before allocation, across every table.
    budget[0] -= len(rows) * sum(len(dump(k).encode()) + 1 for k in names)
    if budget[0] < 0:
        raise ValueError("excessive table expansion")
    result = []
    for row in rows:
        if type(row) is not list or len(row) != len(names):
            raise ValueError("wrong row width")
        result.append({k: _decode(v, budget) for k, v in zip(names, row, strict=True)})
    return result


def _lines(raw):
    result = raw.removesuffix("\n").split("\n")
    if len(result) > MAX_ROWS:
        raise ValueError("too many records")
    records = [_parse(line) for line in result]
    if not all(type(r) is dict for r in records):
        raise ValueError("JSONL expects objects")
    return records


def _runs(raw):
    lines = raw.splitlines(keepends=True)
    if not lines or len(lines) > MAX_ROWS:
        raise ValueError("invalid line count")
    runs = [[sum(1 for _ in group), line] for line, group in groupby(lines)]
    return dump({"line_runs": runs, "fields": ["repeat", "text"]})


def _unroll(packet):
    if (
        type(packet) is not dict
        or set(packet) != {"fields", "line_runs"}
        or packet["fields"] != ["repeat", "text"]
        or type(packet["line_runs"]) is not list
        or not 1 <= len(packet["line_runs"]) <= MAX_ROWS
    ):
        raise ValueError("invalid run packet")
    chunks = []
    size = lines = 0
    for pair in packet["line_runs"]:
        if type(pair) is not list or len(pair) != 2:
            raise ValueError("invalid run")
        n, line = pair
        if type(n) is not int or n <= 0 or type(line) is not str or not line:
            raise ValueError("invalid repetition")
        size += n * len(line.encode())
        lines += n
        if size > MAX_BYTES or lines > MAX_ROWS:
            raise ValueError("excessive log expansion")
        chunks.append(line * n)
    raw = "".join(chunks)
    if _runs(raw) != dump(packet):
        raise ValueError("noncanonical runs")
    return raw


def expand_compact(text: str, kind: str) -> str:
    """Restore JSON values in canonical form or exact log text using trusted mode metadata."""
    check_text(text)
    if kind in ("small", "unsupported"):
        return text
    if kind not in KINDS:
        raise ValueError("unknown compact format")
    if kind == "rows":
        return restore_rows(text)
    if kind == "labels":
        return restore_labels(text)
    if kind == "lines":
        return restore_lines(text)
    packet = _parse(text)
    if kind == "fields":
        return restore_fields(packet)
    if kind == "keyed":
        return unfactor(packet)
    if kind == "pattern":
        return unpattern(packet)
    if kind == "runs":
        return _unroll(packet)
    if kind == "minified":
        return dump(packet)
    value = _decode(packet, [MAX_BYTES])
    if kind == "jsonl":
        if type(value) is not list or not all(type(row) is dict for row in value):
            raise ValueError("expected records")
        restored = "\n".join(dump(row) for row in value)
    else:
        restored = dump(value)
    check_text(restored)
    return restored


def compact(raw: str, count: Callable[[str], int], minimum=8, *, format="json") -> Choice:
    """Optimize supported data if the measured saving warrants it. Never truncate."""
    if type(minimum) is not int or minimum < 0 or format not in FORMATS + LAB:
        raise ValueError("invalid format or minimum")
    check_text(raw)
    before = count(raw)
    try:
        if format in ("log", "trace", "lines", "labels"):
            original = raw
            options = [("runs", _runs(raw))]
            if format == "labels":
                try:
                    options.append(("labels", labelled(raw)))
                except ValueError:
                    pass
            if format == "lines":
                try:
                    options.append(("lines", line_table(raw)))
                except ValueError:
                    pass
            if format == "trace":
                try:
                    options.append(("pattern", pattern(raw)))
                except ValueError:
                    pass
        elif format == "fields":
            value = _parse(raw)
            original = dump(value)
            options = [("fields", fields(value))]
        elif format in ("rows", "guarded"):
            value = _parse(raw)
            original = dump(value)
            options = [("rows", text) for text in row_choices(value, guarded=format == "guarded")]
        else:
            jsonl = format == "jsonl"
            value = _lines(raw) if jsonl else _parse(raw)
            if type(value) not in (list, dict):
                raise ValueError("expected structured content")
            original = "\n".join(dump(r) for r in value) if jsonl else dump(value)
            tree = dump(_encode(value))
            options = [("jsonl" if jsonl else "tree", tree)]
            if not jsonl and tree != original:
                options.append(("minified", original))
            elif not jsonl:
                options = [("minified", original)]
            if format == "keyed":
                try:
                    options.append(("keyed", factor(value, count)))
                except ValueError:
                    pass
        measured = [
            (count(text), kind, text)
            for kind, text in options
            if text != raw and len(text.encode()) <= MAX_BYTES
        ]
        if measured:
            after, kind, text = min(measured)
            if before - after >= max(1, minimum):
                if expand_compact(text, kind) != original:
                    raise ValueError("compaction did not round-trip")
                return Choice(text, before, after, kind)
        return Choice(raw, before, before, "small")
    except ValueError:
        return Choice(raw, before, before, "unsupported")
