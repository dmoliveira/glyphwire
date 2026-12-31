"""Controls for explicit preferences, denied choices and mixed inventories."""

from collections import Counter

from bench.ci_updates.direct import damaged

from .study import ARMS, QUERIES, candidates, fixtures, prepare, verdict


def check():
    counts = Counter()
    blocked = 0
    direct = 0
    for _, text, pages, expected in fixtures():
        available = candidates(pages)
        counts[len(available), expected] += 1
        # The explicitly typed control obtains its target from the caller.
        preference = next(name for name, texts in QUERIES.items() if text in texts)
        answer = preference if preference in available else "hold"
        if answer != expected or candidates(pages[::-1]) != available[::-1]:
            raise ValueError("direct result mismatch")
        direct += 1
        for bad in damaged(pages):
            try:
                candidates(bad)
            except ValueError:
                blocked += 1
            else:
                raise ValueError("accepted damaged evidence")
        for arm in ARMS:
            _, grammar, codes, options = prepare(text, pages, arm)
            if codes[expected] not in grammar:
                raise ValueError("required choice missing")
            if not verdict(codes[expected], True, expected, codes, options)["passed"]:
                raise ValueError("valid choice rejected")
            for invalid in ("", codes[expected] + " ", codes[expected] + "\n", "STOP"):
                if verdict(invalid, True, expected, codes, options)["accepted"]:
                    raise ValueError("malformed choice accepted")
            if verdict(codes[expected], False, expected, codes, options)["accepted"]:
                raise ValueError("truncated reply accepted")
            for name in set(QUERIES) - set(available) - {"hold"}:
                if verdict(codes[name], True, expected, codes, options)["accepted"]:
                    raise ValueError("unavailable choice accepted")
    if direct != 96 or blocked != 768:
        raise ValueError("incomplete controls")
    print("Explicit preferences", direct, "blocked", blocked, "options", dict(counts))


if __name__ == "__main__":
    check()
