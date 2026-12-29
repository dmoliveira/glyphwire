"""New held-out requests for the compact variable + operator + integer profile."""

import random

from glyphwire import Action
from glyphwire.delta import CODES

from .tasks import Task

# Variable, function, requirement with a distinct surface form for each case.
REQUIREMENTS = {
    ">=": [
        ("score", "qualified", "Qualifying requires {n} points or more. Include the cutoff."),
        ("age", "admitted", "The minimum age is {n}. Applicants that old are eligible."),
        ("units", "ships", "Allow shipping once stock reaches {n} units."),
        ("hours", "credited", "Give credit for a minimum of {n} hours."),
    ],
    "<=": [
        ("count", "allowed", "The group size limit is {n}, including groups right at the limit."),
        ("weight", "fits", "Accept packages no heavier than {n}."),
        ("retries", "valid", "Up to and including {n} retries are valid."),
        ("width", "fits", "The maximum permitted width is {n}."),
    ],
    ">": [
        ("days", "late", "Only mark overdue after more than {n} days."),
        ("size", "overflow", "Overflow starts above {n}. A buffer of exactly {n} is fine."),
        ("level", "warn", "Trigger the warning once the level exceeds {n}."),
        ("errors", "escalate", "Escalate when there are over {n} errors, excluding {n} itself."),
    ],
    "<": [
        ("points", "eliminated", "Eliminate a player only for a score under {n}."),
        ("seats", "short", "A shortage means fewer than {n} seats."),
        ("total", "discount", "Give the discount for totals strictly below {n}."),
        ("balance", "low", "Flag a low balance when it drops below {n}."),
    ],
    "==": [
        ("port", "matches", "Accept the single port number {n} and no others."),
        ("code", "ok", "Only status code {n} should indicate success."),
        ("version", "compatible", "Require an exact match with version {n}."),
        ("count", "complete", "Return true only for a total of exactly {n}."),
    ],
    "!=": [
        ("status", "retry", "Retry for every status except {n}."),
        ("key", "allowed", "Permit all keys other than {n}."),
        ("channel", "active", "Disable channel {n} only. All other channels must remain active."),
        ("number", "different", "Detect whether the supplied number differs from {n}."),
    ],
    "+": [
        ("hours", "extend", "Extend the duration by {n} hours."),
        ("cost", "bill", "Add a fixed fee of {n} to the base cost."),
        ("index", "shift", "Move the index forward by {n} positions."),
        ("score", "bonus", "Award {n} extra points on top of the current score."),
    ],
    "-": [
        ("credits", "charge", "Deduct {n} from the available credits."),
        ("stock", "remaining", "Report the stock left after removing {n} units."),
        ("amount", "discounted", "Subtract a flat discount of {n} from the original amount."),
        ("offset", "rewind", "Rewind the offset by {n} positions."),
    ],
    "*": [
        ("boxes", "units", "There are {n} units per box. Return the total units."),
        ("days", "earnings", "Pay {n} per day. Return the full earnings."),
        ("rows", "cells", "Every row has {n} cells. Return the overall cell count."),
        ("quantity", "total", "Each item costs {n}. Compute the price for this quantity."),
    ],
}
OUTSIDE = [
    "Return the square of the input.",
    "Return the absolute difference between the input and 12.",
    "Determine if the input is odd.",
    "Return one of two string labels depending on the input.",
    "Clamp the value to the inclusive interval from 1 to 9.",
    "Round the input down to the nearest multiple of ten.",
    "Divide the input by 4 and keep the fractional part.",
    "Check whether the input is one of 3, 8, or 15.",
    "Report the input modulo 7.",
]


def cases(n, seed, families, start):
    if not 0 <= start < start + n <= 36 or not set(families) <= {"edit", "unsupported"}:
        raise ValueError("invalid selection")
    result = []
    for i in range(start, start + n):
        rng = random.Random(f"confirm:{seed}:{i}")
        op = list(REQUIREMENTS)[i % 9]
        var, func, phrase = REQUIREMENTS[op][i // 9]
        number = rng.randint(5, 58)
        bad_op = rng.choice([k for k in CODES if k != op and (k in "+-*") == (op in "+-*")])
        bad = f"{op} {number - 2}" if i % 3 == 0 else f"{bad_op} {number}"
        ref = rng.choice("BDEFHKMNPQ")
        line = 2 + i % 3
        comment = "    # Input is an integer.\n" if line >= 3 else ""
        source = (
            f"def {func}({var}):\n"
            + comment
            + ("\n" if line == 4 else "")
            + f"    return {var} {bad}\n"
        )
        for family in families:
            if family == "unsupported" and i >= len(OUTSIDE):
                continue
            request = phrase.format(n=number) if family == "edit" else OUTSIDE[i]
            expected = (
                Action("patch", ref, line, f"    return {var} {op} {number}")
                if family == "edit"
                else Action("hold")
            )
            result.append(
                Task(
                    f"{family}-{i:02}",
                    family,
                    request,
                    expected,
                    ref,
                    context=source,
                    repair=(op, number, var, line),
                )
            )
    if not result:
        raise ValueError("empty selection")
    return result
