"""Fresh finite flag contracts. No model or held-out observations select a rule."""

from itertools import product
from pathlib import Path

from ..fallback.ledger import require

OUT = Path("results/options25")
# Each row gives the intended order, the new option, and the old implementation style.
TASKS = {
    "invoice": ("pick", "void paid late", "void", 0),
    "channel": ("pick", "muted priority digest", "priority", 1),
    "parcel": ("pick", "returned delivered shipped", "shipped", 2),
    "badge": ("pick", "guest staff sponsor", "staff", 0),
    "job": ("pick", "paused queued active", "paused", 2),
    "review": ("pick", "approved pending draft", "draft", 1),
    "title": ("chain", "reverse brackets tag", "brackets", 2),
    "serial": ("chain", "tag reverse quote", "tag", 0),
    "label": ("chain", "brackets quote reverse", "reverse", 1),
    "caption": ("chain", "quote tag brackets", "tag", 1),
    "heading": ("chain", "reverse tag brackets", "brackets", 0),
    "item": ("chain", "quote brackets tag", "quote", 2),
}
CODE = {
    "reverse": "text[::-1]",
    "brackets": "'[' + text + ']'",
    "quote": """'"' + text + '"'""",
    "tag": "'id:' + text",
}
MEANING = {
    "reverse": "reverse the entire string",
    "brackets": "enclose the string in square brackets",
    "quote": "enclose the string in double quotes",
    "tag": "prefix the string with 'id:'",
}
TEXTS = ("Ab", "é-7", "", 'x|["z"]')
PERMS = ((2, 0, 1), (1, 2, 0), (0, 2, 1), (2, 1, 0), (1, 0, 2), (0, 1, 2))


def details(k):
    kind, flags, new, style = TASKS[k]
    order = flags.split()
    args = [order[i] for i in PERMS[list(TASKS).index(k) % 6]]
    return kind, order, new, style, args


def source(k):
    kind, order, new, style, args = details(k)
    a, b = [x for x in order if x != new]
    head = f"def {k}(text, {', '.join(args)}):\n"
    if kind == "pick":
        if style == 0:
            body = f"    if {a}:\n        return '{a}'\n    if {b}:\n        return '{b}'\n    return text"
        elif style == 1:
            body = f"    result = text\n    if {b}:\n        result = '{b}'\n    if {a}:\n        result = '{a}'\n    return result"
        else:
            body = f"    return '{a}' if {a} else ('{b}' if {b} else text)"
    else:
        lines = []
        for i, flag in enumerate((a, b)):
            expr = CODE[flag]
            lines.append(
                f"    text = {expr} if {flag} else text"
                if style == 1 or (style == 2 and i == 1)
                else f"    if {flag}:\n        text = {expr}"
            )
        body = "\n".join([*lines, "    return text"])
    return dict(start=1, body=head + body)


def rule(k, mode):
    kind, order, _, _, _ = details(k)
    return render(kind, order, mode)


def render(kind, order, mode):
    import keyword
    import re

    require(kind in ("pick", "chain"), "unknown policy")
    require(
        len(order) == 3
        and all(
            isinstance(n, str)
            and re.fullmatch(r"[A-Za-z_][a-zA-Z_0-9]{0,63}", n)
            and not keyword.iskeyword(n)
            for n in order
        )
        and len(set(order)) == 3,
        "provide three distinct ASCII Python identifiers",
    )
    a, b, c = order
    if mode == "brief":
        return ""
    if mode == "prose":
        if kind == "pick":
            return (
                f"If several flags are true, {a} overrides both {b} and {c}, and {b} overrides {c}."
            )
        return f"Apply all enabled transformations in this order, first {a}, then {b}, and finally {c}."
    require(mode == "compact", "unknown condition")
    return (
        "First true wins: " if kind == "pick" else "Apply enabled left to right: "
    ) + f"{a}>{b}>{c}"


def expected(k, text, flags, base=False):
    kind, order, new, _, args = details(k)
    enabled = {n for n, v in zip(args, flags, strict=True) if v}
    if base:
        enabled.discard(new)
    for n in order:
        if n not in enabled:
            continue
        if kind == "pick":
            return n
        if n == "reverse":
            text = "".join(reversed(text))
        if n == "tag":
            text = f"id:{text}"
        if n == "brackets":
            text = f"[{text}]"
        if n == "quote":
            text = f'"{text}"'
    return text


def tests(k):
    _, _, new, _, args = details(k)
    return [
        dict(
            call=k + repr((text, *bits)),
            want=["return", repr(expected(k, text, bits))],
            before=["return", repr(expected(k, text, bits, True))],
            group=(
                "control"
                if not bits[args.index(new)]
                else "single"
                if sum(bits) == 1
                else "interaction"
            ),
        )
        for text in TEXTS
        for bits in product((False, True), repeat=3)
    ]


def prompt(k, mode):
    kind, _, new, _, _ = details(k)
    task = f"When {new} is enabled, " + (
        f"return the string '{new}'." if kind == "pick" else MEANING[new] + "."
    )
    example = next(t for t in tests(k) if t["group"] == "single")
    lines = [
        task + " Preserve existing behavior when it is off.",
        rule(k, mode),
        f"Example {example['call']} should return {example['want'][1]}.",
    ]
    return "\n".join(
        [v for v in lines if v]
        + [f"{i}|{s}" for i, s in enumerate(source(k)["body"].splitlines(), 1)]
    )
