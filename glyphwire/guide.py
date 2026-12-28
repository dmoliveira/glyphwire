"""Short in-band directions. Only teach the operations a task needs."""

from .actions import Action, encode

EXAMPLES = {
    "read": ("read file B", Action("read", "B")),
    "range": ("read lines 3 to 7 of B", Action("read", "B", start=3, end=7)),
    "search": ("find name in B", Action("search", "B", text="name")),
    "patch": ("replace line 2 in B", Action("patch", "B", 2, "    return x")),
    "test": ("run suite D", Action("test", "D")),
    "finding": ("report file B line 3", Action("finding", "B", 3)),
    "choose": ("choose item B", Action("choose", "B")),
    "answer": ("return text", Action("answer", text="example")),
    "done": ("finished", Action("done")),
    "hold": ("hold", Action("hold")),
}
PREAMBLE = "Output only one action. Use the actual ID and values. Examples (reply with the right side only):\n"


def guide(*ops: str) -> str:
    """Host-controlled prompt fragment. No untrusted values are interpolated."""
    if not ops or any(op not in EXAMPLES for op in ops):
        raise ValueError("specify known operations")
    return PREAMBLE + "\n".join(f"{EXAMPLES[op][0]} -> {encode(EXAMPLES[op][1])}" for op in ops)
