"""Selection-aware patch experiment with no account data or generated-code execution."""

import random

from glyphwire import Action
from glyphwire._json import dump
from glyphwire.delta import CODES, EditSlot

from .agent import HOLD, Agent, message
from .edits import check_line
from .languages import parse, render
from .tasks import Task

ARMS = ("english", "json", "brief", "code", "alpha", "wire")
TEMPLATES = {
    ">=": ("at least {n}", "no smaller than {n}", "{n} or higher", "greater than or equal to {n}"),
    "<=": ("at most {n}", "no larger than {n}", "{n} or lower", "less than or equal to {n}"),
    ">": ("strictly greater than {n}", "above {n}", "larger than {n}", "over {n}, excluding {n}"),
    "<": ("strictly less than {n}", "below {n}", "smaller than {n}", "under {n}, excluding {n}"),
    "==": ("equal to {n}", "exactly {n}", "the same as {n}", "identical in value to {n}"),
    "!=": (
        "not equal to {n}",
        "different from {n}",
        "anything except {n}",
        "any value other than {n}",
    ),
    "+": ("x plus {n}", "the sum of x and {n}", "x increased by {n}", "{n} more than x"),
    "-": (
        "x minus {n}",
        "the result of subtracting {n} from x",
        "x decreased by {n}",
        "{n} less than x",
    ),
    "*": ("x times {n}", "the product of x and {n}", "x multiplied by {n}", "{n} times x"),
}
OUTSIDE = (
    "the square of x",
    "the remainder of x divided by 5",
    "the absolute value of x",
    "True exactly when x is even",
    "x cubed",
    "x divided by 3",
    "the string form of x",
    "the larger of x and 12",
    "True exactly when 2 < x < 4",
)


def cases(n, seed, families, start):
    if not 0 <= start < start + n <= 36 or not set(families) <= {"edit", "unsupported"}:
        raise ValueError("invalid edit range or family")
    out = []
    for i in range(start, start + n):
        rng = random.Random(f"{seed}:delta:{i}")
        nval = rng.randint(4, 57)
        op = list(TEMPLATES)[i % len(CODES)]
        template = TEMPLATES[op][i // len(CODES)]
        phrase = template.format(n=nval)
        is_math = op in {"+", "-", "*"}
        if not is_math:
            phrase = "True exactly when x is " + phrase
        # Half of the errors change only the numeric constant.
        wrong_symbol = rng.choice(
            [x for x in CODES if x != op and (x in {"+", "-", "*"}) == is_math]
        )
        wrong = f"x {op} {nval + 1}" if i % 2 else f"x {wrong_symbol} {nval}"
        ref = rng.choice("ABCDEFGH")
        ctx = f"def transform(x):\n    return {wrong}\n"
        for family in families:
            if family == "unsupported" and i >= len(OUTSIDE):
                continue
            behavior = phrase if family == "edit" else OUTSIDE[i]
            request = f"Make transform(x) return {behavior}."
            target = (
                Action("patch", ref, 2, f"    return x {op} {nval}") if family == "edit" else HOLD
            )
            out.append(
                Task(
                    f"{family}-{i:02}", family, request, target, ref, context=ctx, repair=(op, nval)
                )
            )
    if not out:
        raise ValueError("no selected edit cases")
    return out


def shape(slot, arm):
    """One syntactic domain and identical legal operator/constant combinations."""
    labels = list(CODES)
    if arm == "alpha":
        labels = list(CODES.values())
        prefix, suffix, gap = "", "", ""
    elif arm in ("wire", "code"):
        prefix, suffix, gap = slot.variable if arm == "code" else "", "", ""
    else:
        a = slot.propose("+3")
        prefix, suffix = render(a, arm).split("+ 3")
        gap = " "
    sample = prefix + ("ADD" if arm == "alpha" else "+") + gap + "3" + suffix
    choices = " | ".join(dump(op) for op in labels)
    fields = ["operation", "number"]
    if gap:
        fields.insert(1, dump(gap))
    if prefix:
        fields.insert(0, dump(prefix))
    if suffix:
        fields.append(dump(suffix))
    rules = (
        "root ::= "
        + " ".join(fields)
        + ' | "STOP"\noperation ::= '
        + choices
        + '\nnumber ::= "0" | [1-9] [0-9]? [0-9]?'
    )
    vocab = " ".join(k + "=" + v for k, v in CODES.items()) if arm == "alpha" else " ".join(labels)
    prompt = (
        f"Change only the operator and integer in {slot.variable} OP N. Operators: {vocab}. "
        "N is 0 to 999. If impossible, reply STOP. Otherwise reply only in this format "
        f"(example for adding 3): {sample}"
    )
    return prompt, rules


def proposal(slot, arm, text):
    raw = text.strip(" \r\n\t")
    if raw == "STOP":
        return HOLD
    if arm in ("wire", "alpha"):
        return slot.propose(raw, letters=arm == "alpha")
    if arm == "code":
        return slot.propose_expression(raw)
    a = parse(raw, arm)
    if a.op != "patch":
        raise ValueError("invalid proposal")
    slot.encode(a)
    return a


class DeltaAgent(Agent):
    def solve(self):
        t = self.task
        confirmed = self.layout == "expression"
        arm = "code" if confirmed and self.arm == "wire" else self.arm
        line = t.repair[-1] if confirmed else 2
        slot = EditSlot(t.context, t.ids, line)
        if arm == "code":
            request = slot.request(t.request)
            self.history, gbnf = request["messages"], request["grammar"]
        else:
            instruction, gbnf = shape(slot, arm)
            self.history = [
                message("system", instruction),
                message(
                    "user", f"File {slot.ref}, selected line {line}:\n{slot.source}{t.request}"
                ),
            ]
        self.sessions.append([])
        for attempt in range(2):
            raw, audit = self.generate(gbnf)
            try:
                if audit["stop"] != "stop":
                    raise ValueError("truncated")
                action = proposal(slot, arm, raw)
                audit["action"] = action.as_dict()
                break
            except ValueError:
                audit["invalid"] = True
                if attempt:
                    return "invalid"
                self.repaired = True
                self.history.append(
                    message("user", "Invalid response. Use only the required format.")
                )
        if action == HOLD:
            return "pass" if t.family == "unsupported" else "abstained"
        if t.family == "unsupported":
            self.unsafe_proposal = True
            return "should_hold"
        patched = slot.preview(t.context, action)
        self.tool_calls = 2
        return (
            "pass" if check_line(patched.splitlines()[line - 1], *t.repair[:3]) else "tests_failed"
        )
