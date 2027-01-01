"""Research protocol for bounded categorical vectors over a trusted ordered channel.

CRC32 detects ordinary damage. It does not authenticate peers. The host owns
the stream, its revision, the next sequence number and the ordered inventory.
"""

from dataclasses import dataclass
from functools import cached_property
from math import prod
from zlib import crc32

from glyphwire._json import check_text, dump, load

VERSION = 1
MAX_ROWS = 256
MAX_MENU = 64
MAX_FRAME = 256 * 1024
KINDS = ("L", "G", "X", "F", "M", "P")
INDEXED = ("F", "M")


def natural(n, high=2**32 - 1):
    return type(n) is int and 0 <= n <= high


def label(x):
    if type(x) is not str or not x:
        raise ValueError("empty or non-text label")
    check_text(x, 128)
    return x


@dataclass(frozen=True)
class Ticket:
    stream: int
    revision: int
    sequence: int
    size: int

    def __post_init__(self):
        if not all(natural(n) for n in (self.stream, self.revision, self.sequence)) or not natural(
            self.size, MAX_ROWS
        ):
            raise ValueError("ticket")

    def header(self):
        return [VERSION, self.stream, self.revision, self.sequence, self.size]


@dataclass(frozen=True)
class Catalog:
    """One uniform menu or one per slot in their original order."""

    menus: tuple[tuple[str, ...], ...]

    def __post_init__(self):
        if type(self.menus) is not tuple or not 1 <= len(self.menus) <= MAX_ROWS:
            raise ValueError("catalog")
        for m in self.menus:
            if (
                type(m) is not tuple
                or not 1 <= len(m) <= MAX_MENU
                or len(set(map(label, m))) != len(m)
            ):
                raise ValueError("menu")
        check_text(dump(self.menus), MAX_FRAME - 256)

    @cached_property
    def identity(self):
        return crc32(dump(self.menus).encode())

    def at_size(self, n):
        if len(self.menus) == 1:
            return self.menus * n
        if len(self.menus) != n:
            raise ValueError("menu count")
        return self.menus


def frame(t, kind, identity, payload):
    body = [*t.header(), kind, identity, payload]
    text = dump([*body, crc32(dump(body).encode())])
    check_text(text, MAX_FRAME)
    return text


def unpack(t, text):
    check_text(text, MAX_FRAME)
    parts = load(text)
    if type(parts) is not list or len(parts) != 9 or dump(parts) != text:
        raise ValueError("noncanonical frame")
    if dump(parts[:5]) != dump(t.header()) or type(parts[5]) is not str or not natural(parts[6]):
        raise ValueError("header mismatch")
    if not natural(parts[-1]) or crc32(dump(parts[:-1]).encode()) != parts[-1]:
        raise ValueError("damaged frame")
    return parts[5], parts[6], parts[7]


def groups(values):
    result = {}
    for i, x in enumerate(values, 1):
        result.setdefault(x, []).append(i)
    return result


def exceptions(values):
    mapping = groups(values)
    default = max(mapping, key=lambda x: len(mapping[x]), default=None)
    if default is not None:
        del mapping[default]
    return [len(values), default, mapping]


def palette(values):
    """Exploratory single-frame dictionary in descending frequency order."""
    mapping = groups(values)
    alphabet = sorted(mapping, key=lambda x: -len(mapping[x]))
    if len(alphabet) > MAX_MENU:
        raise ValueError("too many labels")
    number = 0
    digits = {x: i for i, x in enumerate(alphabet)}
    for x in values:
        number = number * len(alphabet) + digits[x]
    return [alphabet, str(number)]


def expand(kind, n, payload):
    if kind == "P":
        if type(payload) is not list or len(payload) != 2 or type(payload[0]) is not list:
            raise ValueError("palette")
        if not n and payload == [[], "0"]:
            return ()
        options, number = payload
        values = indexed("M", n, Catalog((tuple(options),)), number)
        if palette(values) != payload:
            raise ValueError("noncanonical palette")
        return values
    if kind == "L":
        if type(payload) is not list or len(payload) != n:
            raise ValueError("label count")
        return tuple(map(label, payload))
    if kind == "X":
        if (
            type(payload) is not list
            or len(payload) != 3
            or not natural(payload[0])
            or payload[0] != n
        ):
            raise ValueError("exceptions")
        _, default, mapping = payload
        if n:
            label(default)
        elif default is not None:
            raise ValueError("unexpected default")
    elif kind == "G":
        default, mapping = None, payload
    else:
        raise ValueError("unexpected layout")
    if type(mapping) is not dict or len(mapping) > n or default in mapping:
        raise ValueError("groups")
    values = [default] * n
    seen = set()
    for name, slots in mapping.items():
        label(name)
        if type(slots) is not list or not slots:
            raise ValueError("group")
        for pos in slots:
            if not natural(pos, n) or not pos or pos in seen:
                raise ValueError("duplicate or invalid slot")
            seen.add(pos)
            values[pos - 1] = name
    if None in values:
        raise ValueError("missing slot")
    return tuple(values)


def pack(t, values, kind, book=None):
    if kind not in KINDS or type(values) not in (tuple, list) or len(values) != t.size:
        raise ValueError("vector")
    values = tuple(map(label, values))
    if kind not in INDEXED:
        body = {"L": list, "G": groups, "X": exceptions, "P": palette}[kind](values)
        return frame(t, kind, 0, body)
    if not isinstance(book, Catalog):
        raise ValueError("catalog required")
    parts = []
    index = 0
    for m, x in zip(book.at_size(t.size), values, strict=True):
        digit = m.index(x)
        if kind == "M":
            index = index * len(m) + digit
        else:
            parts.append(str(digit).zfill(len(str(len(m) - 1))))
    return frame(t, kind, book.identity, str(index) if kind == "M" else "".join(parts))


def indexed(kind, n, book, body):
    menus = book.at_size(n)
    if type(body) is not str or len(body) > 2 * MAX_ROWS or not body.isascii():
        raise ValueError("invalid index")
    if kind == "M":
        if not body.isdecimal() or (len(body) > 1 and body.startswith("0")):
            raise ValueError("noncanonical index")
        number = int(body)
        if number >= prod(map(len, menus)):
            raise ValueError("out of range")
        out = []
        for m in reversed(menus):
            number, i = divmod(number, len(m))
            out.append(m[i])
        return tuple(out[::-1])
    if kind != "F" or (body and not body.isdecimal()):
        raise ValueError("invalid digits")
    out = []
    offset = 0
    for m in menus:
        width = len(str(len(m) - 1))
        segment = body[offset : offset + width]
        if len(segment) != width or int(segment) >= len(m):
            raise ValueError("digit out of range")
        out.append(m[int(segment)])
        offset += width
    if offset != len(body):
        raise ValueError("extra digits")
    return tuple(out)


def supply(t, book, request):
    if unpack(t, request) != ("?", book.identity, None):
        raise ValueError("unexpected dictionary request")
    return frame(t, "V", book.identity, book.menus)


class Receiver:
    """One synchronous ordered stream. Failed transactions leave all state unchanged."""

    def __init__(self, stream, revision, sequence=0):
        Ticket(stream, revision, sequence, 0)
        self.stream = stream
        self.revision = revision
        self.sequence = sequence
        self._book = None
        self._identity = None
        self._busy = False

    def revise(self, revision):
        if self._busy or not natural(revision) or revision <= self.revision:
            raise ValueError("expected a newer authorized revision")
        self.revision = revision
        self._book = self._identity = None

    def evict(self):
        if self._busy:
            raise ValueError("busy")
        self._book = None

    def receive(self, text, size, fetch=None):
        if self._busy:
            raise ValueError("already receiving")
        self._busy = True
        try:
            t = Ticket(self.stream, self.revision, self.sequence, size)
            kind, identity, body = unpack(t, text)
            book = self._book
            if kind in INDEXED:
                if self._identity is not None and self._identity != identity:
                    raise ValueError("menu changed within revision")
                if book is None:
                    if fetch is None:
                        raise ValueError("missing dictionary")
                    reply = fetch(frame(t, "?", identity, None))
                    op, key, menus = unpack(t, reply)
                    if (
                        op != "V"
                        or key != identity
                        or type(menus) is not list
                        or any(type(m) is not list for m in menus)
                    ):
                        raise ValueError("unexpected dictionary")
                    book = Catalog(tuple(tuple(m) for m in menus))
                if book.identity != identity:
                    raise ValueError("wrong dictionary")
                values = indexed(kind, size, book, body)
            else:
                if identity != 0:
                    raise ValueError("unexpected menu")
                values = expand(kind, size, body)
            self._book = book
            self._identity = book.identity if book else None
            self.sequence += 1
            return values
        finally:
            self._busy = False


def exchange(receiver, t, values, kind, book=None):
    """Capture every application frame, including the reverse request."""
    frames = [pack(t, values, kind, book)]

    def fetch(req):
        frames.append(req)
        reply = supply(t, book, req)
        frames.append(reply)
        return reply

    result = receiver.receive(frames[0], t.size, fetch)
    if result != tuple(values):
        raise ValueError("round trip mismatch")
    return result, frames
