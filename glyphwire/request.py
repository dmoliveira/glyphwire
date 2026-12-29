"""Surgical JSON chat-request edits. Preserve all unselected input bytes."""

from collections.abc import Callable
from dataclasses import dataclass
from json import JSONDecoder

from ._json import MAX_BYTES, dump, load
from .compact import FORMATS, compact
from .records import optimize


def _members(src, begin):
    # Caller has already validated grammar, duplicate keys, depth and size.
    decoder = JSONDecoder()

    def skip(i):
        while src[i] in " \r\n\t":
            i += 1
        return i

    begin = skip(begin)
    obj = src[begin] == "{"
    i = skip(begin + 1)
    n = 0
    while src[i] not in "]}":
        key = n
        if obj:
            key, i = decoder.raw_decode(src, i)
            i = skip(skip(i) + 1)
        _, end = decoder.raw_decode(src, i)
        yield key, i, end
        n += 1
        i = skip(end)
        if src[i] == ",":
            i = skip(i + 1)


@dataclass(frozen=True)
class FilteredRequest:
    body: bytes
    changed: int = 0
    saved: int = 0


def filter_request(
    body: bytes, *, tools: set[str], count: Callable[[str], int], minimum=8, format=None
):
    """Filter only host-authenticated named tool records. Never forward data."""
    if format is not None and format not in FORMATS:
        raise ValueError("unsupported request format")
    unchanged = FilteredRequest(body)
    if not tools or len(body) > MAX_BYTES:
        return unchanged
    try:
        src = body.decode()
        envelope = load(src)
    except ValueError:
        return unchanged
    if type(envelope) is not dict or type(envelope.get("messages")) is not list:
        return unchanged
    pos = next(i for key, i, _ in _members(src, 0) if key == "messages")
    parts = []
    last = saved = edits = 0
    for index, start, _ in _members(src, pos):
        msg = envelope["messages"][index]
        if (
            type(msg) is not dict
            or msg.get("role") != "tool"
            or type(msg.get("name")) is not str
            or msg["name"] not in tools
            or type(msg.get("content")) is not str
        ):
            continue
        result = (
            optimize(msg["content"], count, minimum)
            if format is None
            else compact(msg["content"], count, minimum, format=format)
        )
        if result.before <= result.after:
            continue
        _, i, j = next(span for span in _members(src, start) if span[0] == "content")
        parts.extend([src[last:i], dump(result.text)])
        last = j
        saved += result.before - result.after
        edits += 1
    if not edits:
        return unchanged
    parts.append(src[last:])
    output = "".join(parts).encode()
    return FilteredRequest(output, edits, saved) if len(output) <= MAX_BYTES else unchanged
