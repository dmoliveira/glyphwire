"""Exact transfer when both endpoints already hold the same ordered menus."""

import json
from math import prod

from glyphwire._json import dump

from ..vocabulary.codec import costs
from .study import SAMPLE, stress


def menus(rows):
    result = [r[4] for r in rows]
    if not result or any(not m or len(set(m)) != len(m) for m in result):
        raise ValueError("missing or duplicate choices")
    return result


def encode(rows, labels):
    n = 0
    for menu, label in zip(menus(rows), labels, strict=True):
        n = n * len(menu) + menu.index(label)
    return str(n)


def decode(rows, text):
    options = menus(rows)
    limit = prod(map(len, options))
    if not (0 < len(text) <= len(str(limit - 1)) and text.isascii() and text.isdecimal()) or (
        len(text) > 1 and text.startswith("0")
    ):
        raise ValueError("noncanonical index")
    n = int(text)
    if n >= limit:
        raise ValueError("out of range")
    labels = []
    for menu in reversed(options):
        n, i = divmod(n, len(menu))
        labels.append(menu[i])
    return labels[::-1]


def measure(rows, truth):
    code = encode(rows, truth)
    if decode(rows, code) != truth:
        raise ValueError("lost label")
    indices = [m.index(x) for m, x in zip(menus(rows), truth, strict=True)]
    widths = [len(str(len(m) - 1)) for m in menus(rows)]
    digits = "".join(str(i).zfill(w) for i, w in zip(indices, widths, strict=True))
    offset = 0
    for i, w in zip(indices, widths, strict=True):
        if int(digits[offset : offset + w]) != i:
            raise ValueError("lost index")
        offset += w
    return {
        key: costs(value)
        for key, value in dict(
            labels=dump(truth), indices=dump(indices), digits=digits, decimal=code
        ).items()
    }


def audit():
    tasks = json.loads(SAMPLE.read_text())["tasks"]
    batches = {t: measure(**case) for t, case in tasks.items()}
    totals = {
        k: [sum(b[k][i] for b in batches.values()) for i in range(2)]
        for k in ("labels", "indices", "digits", "decimal")
    }
    rows = stress()
    for i in range(256):
        if encode(rows, decode(rows, str(i))) != str(i):
            raise ValueError("ambiguity")
    return dict(
        tokenizers=["o200k_base", "cl100k_base"], totals=totals, batches=batches, stress_vectors=256
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
