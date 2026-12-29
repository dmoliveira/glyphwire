"""Find a test input that distinguishes two fitting one-operation integer rules."""

import operator


def _boolean(checks):
    # Caller already found one passing expression. Outputs are all boolean
    # and the two input sets are disjoint. Bounds apply to integer inputs.
    yes = {x for x, y in checks if y}
    no = {x for x, y in checks if not y}
    for op, above, below, offset in (
        (">=", yes, no, 0),
        (">", yes, no, 1),
        ("<", no, yes, 0),
        ("<=", no, yes, 1),
    ):
        # Above starts at literal+offset. Below ends one smaller.
        start = max(below, default=-1001) + 1 - offset
        stop = min(above, default=1001) + 1 - offset
        for n in range(max(0, start), min(1000, stop)):
            yield op, n
    for op, equal, unequal in (("==", yes, no), ("!=", no, yes)):
        if len(equal) > 1:
            continue
        for n in equal or range(1000):
            if 0 <= n < 1000 and n not in unequal:
                yield op, n


def _arithmetic(checks):
    # One nonzero observation fixes the literal for each operator. If only
    # zero was tested, every multiplier is possible when the output is zero.
    x, y = next(((x, y) for x, y in checks if x), checks[0])
    for op, fn, n in (("+", operator.add, y - x), ("-", operator.sub, x - y)):
        if 0 <= n < 1000 and all(fn(a, n) == b for a, b in checks):
            yield op, n
    if x:
        n = y // x
        if 0 <= n < 1000 and all(a * n == b for a, b in checks):
            yield "*", n
    elif not y:
        for n in range(1000):
            yield "*", n


def distinguishing_input(op, n, checks, functions):
    """Given a verified fit, return a witness if the 9,000-expression grammar disagrees.

    Comparisons change only at their literal or one integer later. Checking
    both boundaries and their neighbors covers every constant interval.
    Two points suffice for affine arithmetic, including x*1 versus x+0.
    """
    alternatives = _boolean(checks) if type(checks[0][1]) is bool else _arithmetic(checks)
    current = functions[op]
    for rival, m in alternatives:
        if (rival, m) == (op, n):
            continue
        other = functions[rival]
        for x in (n - 1, n, n + 1, m - 1, m, m + 1, 0, 1):
            if current(x, n) != other(x, m):
                return x
    return None
