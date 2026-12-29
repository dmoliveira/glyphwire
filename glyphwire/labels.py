"""Compact structured logs while keeping every changing name=value pair intact."""

import re
from itertools import groupby

from ._json import MAX_BYTES, check_text
from .records import MAX_COLUMNS, MAX_ROWS
from .rowwise import _number

# Share only a complete timestamp prefix. Never infer a timezone, offset or interval.
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:")


def _fields(line):
    if not line or not line.isprintable() or line.count(" ") >= MAX_COLUMNS:
        raise ValueError("expected a bounded printable line")
    terms = line.split(" ")
    if "" in terms:
        raise ValueError("expected one space between terms")
    return terms


def labelled(raw):
    """Share invariant words and the date/minute prefix. Group adjacent exact repeats."""
    check_text(raw)
    n = raw.count("\n")
    if not raw.endswith("\n") or not 2 <= n <= MAX_ROWS:
        raise ValueError("expected bounded LF lines")
    runs = [(_fields(line), sum(1 for _ in g)) for line, g in groupby(raw[:-1].split("\n"))]
    width = len(runs[0][0])
    if len(runs) < 2 or any(len(words) != width for words, _ in runs):
        raise ValueError("expected several records of equal width")
    repeat = len(runs) != n
    fixed = {
        i: group[0]
        for i, group in enumerate(zip(*(row for row, _ in runs), strict=True))
        if len(set(group)) == 1
    }
    header = [f"@{n}", "repeat" if repeat else "once"]
    match = STAMP.match(runs[0][0][0])
    if (
        0 not in fixed
        and match
        and all(words[0].startswith(match[0]) and len(words[0]) > 17 for words, _ in runs)
    ):
        header.append("time=" + match[0])
        for words, _ in runs:
            words[0] = words[0][17:]
    header.extend(f"{idx}:{word}" for idx, word in fixed.items())
    lines = [" ".join(header)]
    for words, copies in runs:
        prefix = str(copies) + "x " if repeat else ""
        lines.append(prefix + " ".join(word for idx, word in enumerate(words) if idx not in fixed))
    return "\n".join(lines)


def restore_labels(text):
    """Decode with a strict expansion budget, then reject noncanonical packets."""
    check_text(text)
    if not 2 <= text.count("\n") <= MAX_ROWS:
        raise ValueError("invalid labelled packet")
    head, *lines = text.split("\n")
    if head.count(" ") > MAX_COLUMNS + 2:
        raise ValueError("excessive fixed fields")
    header = head.split(" ")
    if len(header) < 2 or not header[0].startswith("@") or header[1] not in ("once", "repeat"):
        raise ValueError("invalid header")
    n = _number(header[0][1:], MAX_ROWS)
    repeat = header[1] == "repeat"
    fixed, prefix = [], ""
    for word in header[2:]:
        if word.startswith("time=") and not prefix and not fixed and STAMP.fullmatch(word[5:]):
            prefix = word[5:]
            continue
        idx, _, term = word.partition(":")
        pos = _number(idx, MAX_COLUMNS - 1)
        if not term or (fixed and pos <= fixed[-1][0]):
            raise ValueError("invalid fixed term")
        fixed.append((pos, term))
    shared = len(prefix) + sum(len(term.encode()) + 1 for _, term in fixed)
    if n * shared > MAX_BYTES:
        raise ValueError("excessive shared content")
    seen = size = 0
    out = []
    for line in lines:
        count = 1
        if repeat:
            label, _, line = line.partition(" ")
            if not label.endswith("x"):
                raise ValueError("expected a repeat count")
            count = _number(label[:-1], MAX_ROWS)
        seen += count
        size += count * (shared + len(line.encode()) + 1)
        if count < 1 or seen > n or size > MAX_BYTES:
            raise ValueError("excessive log expansion")
        parts = _fields(line)
        if len(parts) + len(fixed) > MAX_COLUMNS:
            raise ValueError("too many log fields")
        parts[0] = prefix + parts[0]
        for pos, term in fixed:
            if pos > len(parts):
                raise ValueError("invalid fixed field position")
            parts.insert(pos, term)
        out.append((" ".join(parts) + "\n") * count)
    raw = "".join(out)
    if seen != n or labelled(raw) != text:
        raise ValueError("noncanonical packet")
    return raw
