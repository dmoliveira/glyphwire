"""Experimental CI log snapshots for an explicitly authorized, single-session read."""

import re
from dataclasses import dataclass

from glyphwire._json import MAX_INT, check_text
from glyphwire.compact import compact, expand_compact
from glyphwire.records import MAX_ROWS

LINE = re.compile(
    r"build=([1-9][0-9]{0,8}) suite=(unit|roundtrip) branch=main "
    r"python=3\.12 shard=([1-9][0-9]{0,3}) id=([A-Z]) result=(passed|failed)"
)
ENTRY = re.compile(r"id=([A-Z]) result=(passed|failed)")


@dataclass(frozen=True)
class Page:
    scope: str
    revision: int
    raw: str
    count: int

    def rows(self):
        check_text(self.scope, 256)
        check_text(self.raw)
        if not self.scope or type(self.revision) is not int or not 1 <= self.revision <= MAX_INT:
            raise ValueError("invalid snapshot identity")
        if (
            type(self.count) is not int
            or not 1 <= self.count <= MAX_ROWS
            or not self.raw.endswith("\n")
            or self.raw.count("\n") != self.count
        ):
            raise ValueError("incomplete inventory")
        rows = {}
        context = None
        for line in self.raw[:-1].split("\n"):
            match = LINE.fullmatch(line)
            if not match:
                raise ValueError("unsupported row")
            build, suite, shard, job, state = match.groups()
            if context is None:
                context = (build, suite)
            if context != (build, suite) or job in rows or int(shard) != len(rows) + 1:
                raise ValueError("mixed or duplicate inventory")
            rows[job] = (line, state)
        return rows


@dataclass(frozen=True)
class Packet:
    text: str
    kind: str
    base: Page | None
    revision: int


def header(page, base, changes):
    return f"base={base.revision} snapshot={page.revision} rows={page.count} changed={changes}"


def read(packet, expected, visible):
    """The caller supplies separate trusted current data and the base actually in context."""
    original = expected.rows()
    check_text(packet.text)
    if type(packet.revision) is not int or packet.revision != expected.revision:
        raise ValueError("stale packet")
    if packet.kind == "changes":
        base = packet.base
        if (
            base is None
            or visible != base
            or base.scope != expected.scope
            or base.revision >= expected.revision
        ):
            raise ValueError("missing or stale base")
        rows = base.rows()
        lines = packet.text.split("\n")
        if lines[0] != header(expected, base, len(lines) - 1):
            raise ValueError("invalid update count")
        last = -1
        index = {job: i for i, job in enumerate(rows)}
        for line in lines[1:]:
            match = ENTRY.fullmatch(line)
            if not match:
                raise ValueError("bad update")
            job, state = match.groups()
            if job not in rows or index[job] <= last or rows[job][1] == state:
                raise ValueError("unexpected, duplicate or out of order update")
            last = index[job]
            rows[job] = (rows[job][0].rsplit("=", 1)[0] + "=" + state, state)
        restored = "".join(line + "\n" for line, _ in rows.values())
    elif packet.kind in ("full", "labels") and packet.base is None:
        restored = packet.text if packet.kind == "full" else expand_compact(packet.text, "labels")
    else:
        raise ValueError("unexpected format")
    if restored != expected.raw or len(original) != expected.count:
        raise ValueError("data changed")
    return restored


def encode(page, visible, count, minimum=8):
    """Use changes only with an exact visible base, stable rows and a measured saving."""
    rows = page.rows()
    choice = compact(page.raw, count, minimum, format="labels")
    full = Packet(choice.text, "labels" if choice.kind == "labels" else "full", None, page.revision)
    if choice.kind not in ("labels", "small", "unsupported"):
        raise ValueError("unexpected full format")
    result = full
    if visible is not None and visible.scope == page.scope:
        if visible.revision >= page.revision:
            raise ValueError("old or reused revision")
        prior = visible.rows()
        if list(prior) == list(rows) and all(
            prior[k][0].rsplit("=", 1)[0] == rows[k][0].rsplit("=", 1)[0] for k in rows
        ):
            changed = [
                f"id={k} result={state}" for k, (_, state) in rows.items() if prior[k][1] != state
            ]
            text = "\n".join([header(page, visible, len(changed)), *changed])
            if choice.after - count(text) >= max(1, minimum):
                result = Packet(text, "changes", visible, page.revision)
    read(result, page, visible)
    return result
