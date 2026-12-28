"""Strict subset shared by all Glyphwire decoders."""

import json
import math

MAX_BYTES = 1_048_576
MAX_INT = 2**53 - 1


def check_text(text: str, limit: int = MAX_BYTES) -> None:
    if type(text) is not str or len(text) > limit or len(text.encode("utf-8")) > limit:
        raise ValueError("expected bounded UTF-8 text")


def _object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def _number(value):
    raise ValueError("non-finite number")


def check_json(value, depth=0):
    if depth > 32:
        raise ValueError("excessive nesting")
    t = type(value)
    if t is str:
        check_text(value)
    elif t is list:
        for item in value:
            check_json(item, depth + 1)
    elif t is dict:
        for key, item in value.items():
            check_text(key)
            check_json(item, depth + 1)
    elif t is int and abs(value) > MAX_INT:
        raise ValueError("integer outside interoperable range")
    elif t is float and not math.isfinite(value):
        raise ValueError("non-finite number")
    elif t not in (bool, int, float, type(None)):
        raise ValueError("unsupported JSON type")


def load(text):
    check_text(text)
    try:
        obj = json.loads(text, object_pairs_hook=_object, parse_constant=_number)
    except RecursionError as exc:
        raise ValueError("excessive nesting") from exc
    check_json(obj)
    return obj


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
