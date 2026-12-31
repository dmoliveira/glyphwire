"""Closed, eight-step Git path sets. No references survive a response."""

from glyphwire._json import dump, load

WIDTH = 8


def bitmap(key, rows):
    masks = {}
    for i, names in enumerate(rows):
        for path in names:
            masks[path] = masks.get(path, 0) | (1 << i)
    groups = {}
    for path in sorted(masks):
        groups.setdefault(masks[path], []).append(path)
    return dump([key, "b", list(groups.items())])


def candidates(key, rows):
    """A null repeats the previous list. Group paths sharing a membership bitmap."""
    adjacent = [None if i and names == rows[i - 1] else names for i, names in enumerate(rows)]
    return {
        "plain": dump([key, rows]),
        "repeat": dump([key, "r", adjacent]),
        "bitmap": bitmap(key, rows),
    }


def choose(key, rows, mode, tokenizer=None):
    if mode == "plain":
        return dump([key, rows])
    options = candidates(key, rows)
    if mode == "bytes":
        return min(options.values(), key=lambda s: len(s.encode()))
    if mode == "tokens":
        return min(options.values(), key=lambda s: len(tokenizer.encode_ordinary(s)))
    raise ValueError("unknown selector")


def paths(names):
    if (
        type(names) is not list
        or any(type(s) is not str or not s or "\0" in s for s in names)
        or any(x >= y for x, y in zip(names, names[1:], strict=False))
    ):
        raise ValueError("expected unique sorted Git paths")
    return names


def decode(text, key, step=None):
    data = load(text)
    if (
        type(data) is not list
        or len(data) not in (2, 3)
        or type(data[0]) is not int
        or data[0] != key
        or type(data[-1]) is not list
    ):
        raise ValueError("wrong scope or shape")
    items = data[-1]
    if step is not None:
        if len(data) != 3 or type(data[1]) is not int or data[1] != step:
            raise ValueError("wrong step")
        return [paths(items)]
    if len(data) == 3 and data[1] == "b":
        rows = [[] for _ in range(WIDTH)]
        seen = set()
        for pair in items:
            if type(pair) is not list or len(pair) != 2:
                raise ValueError("bad group")
            mask, names = pair
            if type(mask) is not int or not 0 < mask < 1 << WIDTH or not paths(names):
                raise ValueError("bad membership")
            if not seen.isdisjoint(names):
                raise ValueError("duplicate path")
            seen.update(names)
            for i, row in enumerate(rows):
                if mask & (1 << i):
                    row.extend(names)
        return [sorted(row) for row in rows]
    if len(items) != WIDTH or (len(data) == 3 and data[1] != "r"):
        raise ValueError("wrong width or tag")
    rows = []
    for names in items:
        if names is None and rows and len(data) == 3:
            rows.append(rows[-1].copy())
        else:
            rows.append(paths(names))
    return rows
