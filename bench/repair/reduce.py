"""Offline diagnostic reduction for a caller-provided, complete test matrix.

No source evaluation. No patch application. Select a low-byte subset of examples
with identical surviving candidates and at least one current failure.
"""

import sys

from glyphwire._json import MAX_BYTES, check_json, dump, load

MAX_STATES = 2048


def masks(matrix):
    check_json(matrix)
    if type(matrix) is not dict or set(matrix) != {"candidates", "tests"}:
        raise ValueError("expected candidates and tests")
    candidates, tests = matrix["candidates"], matrix["tests"]
    if (
        type(candidates) is not list
        or not 1 <= len(candidates) <= 128
        or any(type(c) is not str or not c or len(c) > 256 for c in candidates)
        or len(set(candidates)) != len(candidates)
    ):
        raise ValueError("expected distinct candidate IDs")
    if type(tests) is not list or not 1 <= len(tests) <= 256:
        raise ValueError("expected 1 to 256 tests")
    result = []
    for row in tests:
        if type(row) is not dict or set(row) != {"evidence", "current_pass", "passes"}:
            raise ValueError("unexpected test fields")
        values = row["passes"]
        if (
            type(values) is not list
            or len(values) != len(candidates)
            or type(row["current_pass"]) is not bool
            or any(type(v) is not bool for v in values)
        ):
            raise ValueError("expected a complete boolean row in candidate order")
        # Bit zero demands a failing example. The other bits are rejected candidates.
        mask = int(not row["current_pass"])
        for index, value in enumerate(values, 1):
            if not value:
                mask |= 1 << index
        result.append(mask)
    return result


def union(values, keep):
    mask = 0
    for i in keep:
        mask |= values[i]
    return mask


def choose(values, weights, target):
    # For each attainable union, keep the cheapest subset. The per-item comma
    # cost differs from an actual nonempty JSON array by a constant.
    best = {0: (0, ())}
    for i, mask in enumerate(values):
        for prev, (cost, ids) in list(best.items()):
            now = prev | mask
            option = cost + weights[i], ids + (i,)
            if now not in best or option < best[now]:
                best[now] = option
            if len(best) > MAX_STATES:
                keep = set(range(len(values)))
                for j in sorted(keep, key=weights.__getitem__, reverse=True):
                    if union(values, keep - {j}) == target:
                        keep.remove(j)
                return "greedy", sorted(keep)
    return "minimum", list(best[target][1])


def reduce_matrix(matrix):
    values = masks(matrix)
    candidates = matrix["candidates"]
    tests = matrix["tests"]
    target = union(values, range(len(values)))
    if not target & 1:
        return dict(status="hold", reason="no failing test")
    weights = [len(dump(t["evidence"]).encode()) + 1 for t in tests]
    method, indices = choose(values, weights, target)
    if union(values, indices) != target:
        raise ValueError("lost evidence")
    survivors = [c for j, c in enumerate(candidates, 1) if not target & (1 << j)]
    return dict(
        status="unique" if len(survivors) == 1 else "hold",
        survivors=survivors,
        method=method,
        indices=indices,
        evidence=[tests[i]["evidence"] for i in indices],
    )


if __name__ == "__main__":
    try:
        payload = load(sys.stdin.buffer.read(MAX_BYTES + 1).decode())
        print(dump(reduce_matrix(payload)))
    except (ValueError, RecursionError) as exc:
        sys.exit(f"Invalid test matrix: {exc}")
