"""Lossless call rows. Only the callee field can be replaced."""

from functools import cache
from itertools import combinations

from glyphwire._json import dump

PREFIX = "For each target in order, return the row ID with the most positional arguments. Break ties by smallest ID. Return only a JSON array of integers. Targets: "
HEADER = "\nRows [ID,callee,positional count]: "
LEGEND = "\nCallee aliases: "


@cache
def encodings():
    import tiktoken

    return tuple(tiktoken.get_encoding(k) for k in ("o200k_base", "cl100k_base"))


def costs(text):
    return tuple(len(enc.encode_ordinary(text)) for enc in encodings())


def render(targets, rows, mapping):
    table = [[i, mapping.get(name, name), n] for i, name, n in rows]
    extra = LEGEND + dump({v: k for k, v in mapping.items()}) if mapping else ""
    return PREFIX + dump(targets) + extra + HEADER + dump(table)


def grouped(targets, rows):
    table = {}
    for i, name, n in rows:
        table.setdefault(name, []).append([i, n])
    return PREFIX + dump(targets) + "\nBy callee, rows [ID,positional count]: " + dump(table)


def choose(targets, rows):
    names = sorted({name for _, name, _ in rows})
    if len(names) > 6:
        return {}
    symbols = [s for s in "ABCDEFGHIJKL" if s not in names]
    base = costs(render(targets, rows, {}))
    best, chosen = 0, {}
    for size in range(1, len(names) + 1):
        for subset in combinations(names, size):
            mapping = dict(zip(subset, symbols, strict=False))
            compressed = costs(render(targets, rows, mapping))
            gain = min(x - y for x, y in zip(base, compressed, strict=True))
            if gain > best:
                best, chosen = gain, mapping
    return chosen
