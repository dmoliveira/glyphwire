"""Controlled baselines share the same action semantics, examples and handles."""

import re

from glyphwire import Action, decode, encode
from glyphwire._json import dump, load
from glyphwire.guide import EXAMPLES, PREAMBLE, guide

ARMS = {
    # name -> vocabulary, tool record representation
    "english": ("english", "json"),
    "json": ("json", "json"),
    "brief": ("brief", "json"),
    "letters": ("letters", "json"),
    "brief_table": ("brief", "table"),
    "wire": ("letters", "table"),
}


def render(a: Action, style: str) -> str:
    if style == "letters":
        return encode(a)
    if style == "json":
        return dump(a.as_dict())
    if style == "brief":
        return " ".join(
            [a.op, *(v if k == "ref" else dump(v) for k, v in a.as_dict().items() if k != "op")]
        )
    if style != "english":
        raise ValueError(style)
    r = a.ref
    return {
        "read": f"Read file {r}."
        if a.start is None
        else f"Read lines {a.start} through {a.end} of file {r}.",
        "search": f"Find {dump(a.text)} in file {r}.",
        "patch": f"Replace line {a.line} of file {r} with {dump(a.text)}.",
        "test": f"Run test suite {r}.",
        "finding": f"File {r} has a finding on line {a.line}.",
        "choose": f"Choose item {r}.",
        "answer": f"Answer with {dump(a.text)}.",
        "done": "Done.",
        "hold": "Hold.",
    }[a.op]


def instructions(ops, style):
    if style == "letters":
        return guide(*ops)
    return PREAMBLE + "\n".join(f"{EXAMPLES[o][0]} -> {render(EXAMPLES[o][1], style)}" for o in ops)


# Non-Glyphwire grammars are only used to score the controls.
_PATTERNS = {
    "english": {
        "read": r"Read file (?P<ref>[A-Z])\.",
        "range": r"Read lines (?P<start>[0-9]+) through (?P<end>[0-9]+) of file (?P<ref>[A-Z])\.",
        "test": r"Run test suite (?P<ref>[A-Z])\.",
        "patch": r"Replace line (?P<line>[0-9]+) of file (?P<ref>[A-Z]) with (?P<text>.+)\.",
        "finding": r"File (?P<ref>[A-Z]) has a finding on line (?P<line>[0-9]+)\.",
        "choose": r"Choose item (?P<ref>[A-Z])\.",
        "answer": r"Answer with (?P<text>.+)\.",
        "search": r"Find (?P<text>.+) in file (?P<ref>[A-Z])\.",
        "done": r"Done\.",
        "hold": r"Hold\.",
    },
    "brief": {
        "read": r"read (?P<ref>[A-Z])",
        "range": r"read (?P<ref>[A-Z]) (?P<start>[0-9]+) (?P<end>[0-9]+)",
        "test": r"test (?P<ref>[A-Z])",
        "patch": r"patch (?P<ref>[A-Z]) (?P<line>[0-9]+) (?P<text>.+)",
        "finding": r"finding (?P<ref>[A-Z]) (?P<line>[0-9]+)",
        "choose": r"choose (?P<ref>[A-Z])",
        "answer": r"answer (?P<text>.+)",
        "search": r"search (?P<ref>[A-Z]) (?P<text>.+)",
        "done": r"done",
        "hold": r"hold",
    },
}


def parse(text: str, style: str) -> Action:
    # The chat transport adds whitespace independently of the command syntax.
    text = text.strip(" \t\n\r")
    if style == "letters":
        return decode(text)
    if style == "json":
        return Action.from_dict(load(text))
    for op, pattern in _PATTERNS[style].items():
        if match := re.fullmatch(pattern, text):
            data = {k: v if k == "ref" else load(v) for k, v in match.groupdict().items()}
            return Action("read" if op == "range" else op, **data)
    raise ValueError("not a single action")
