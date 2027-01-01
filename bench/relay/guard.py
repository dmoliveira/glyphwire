"""Optional host guard for already authorized, typed, group-invariant requests.

This is deliberately separate from scoring the unassisted live replies. A host
that already has the rule can compute the exact answer without a model.
"""

import json
from itertools import combinations
from threading import Lock

from glyphwire._json import dump

from .data import archives
from .references import ARMS, RULES, oracle, provide, resolve
from .wire import groups


def selected(page, rule):
    """Second implementation of the nine typed rules, using complete group sets."""
    if rule not in RULES:
        raise ValueError("row-sensitive or unsupported rule")
    sizes = {k: len(v) for k, v in groups(page.labels).items()}
    if rule in ("largest", "smallest"):
        best = (max if rule == "largest" else min)(sizes.values(), default=0)
        return {s for s, n in sizes.items() if n == best}
    if rule == "other":
        return sizes.keys() - {"success", "skipped"}
    if rule == "nonfailure":
        return sizes.keys() - {"failure"}
    if rule == "minority":
        return {s for s, n in sizes.items() if n < sum(sizes.values()) / 2}
    if rule in ("single", "two"):
        return {s for s, n in sizes.items() if n == (1 if rule == "single" else 2)}
    if rule in ("repeat", "nonmajor"):
        result = {s for s, n in sizes.items() if n > 1}
        if rule == "nonmajor":
            result.discard("success")
        return result
    raise ValueError("unsupported")


def positions(page, rule):
    chosen = selected(page, rule)
    return [i for i, s in enumerate(page.labels, 1) if s in chosen]


class Bound:
    """Route replies to the originating instance through a trusted host callback."""

    def __init__(self, page, rule, arm):
        if arm not in ARMS or rule not in RULES:
            raise ValueError("unsupported")
        self._page = page
        self._rule = rule
        self._arm = arm
        self._lock = Lock()
        self._used = False
        self.view, self.frames = provide(page, arm)

    def finish(self, reply):
        with self._lock:
            if self._used:
                return dict(status="defer", reason="used")
            self._used = True
        proposed = resolve(self._page, self._arm, reply)
        expected = positions(self._page, self._rule)
        if proposed != expected:
            return dict(status="defer", reason="mismatch")
        return dict(
            status="answer", run=self._page.run, ids=[self._page.ids[i - 1] for i in expected]
        )


def audit():
    checks = accepted = blocked = 0
    for pages in archives().values():
        for page in pages:
            states = list(groups(page.labels))
            for rule in RULES:
                expected = oracle(page, rule)
                if positions(page, rule) != expected:
                    raise ValueError("host disagreement")
                checks += 1
                for size in range(len(states) + 1):
                    for subset in combinations(states, size):
                        rows = [i for i, s in enumerate(page.labels, 1) if s in subset]
                        letters = "".join(chr(65 + states.index(s)) for s in subset) or "-"
                        for arm, text in (
                            ("letters", letters),
                            ("words", dump(subset)),
                            ("rows", dump(rows)),
                        ):
                            bound = Bound(page, rule, arm)
                            response = bound.finish(text)
                            if rows == expected:
                                if response != dict(
                                    status="answer",
                                    run=page.run,
                                    ids=[page.ids[i - 1] for i in expected],
                                ):
                                    raise ValueError("lost answer")
                                accepted += 1
                            else:
                                if response["status"] != "defer":
                                    raise ValueError("released wrong answer")
                                blocked += 1
                            if bound.finish(text).get("reason") != "used":
                                raise ValueError("reused")
    return dict(typed=checks, accepted=accepted, blocked=blocked, reuse_blocked=blocked + accepted)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
