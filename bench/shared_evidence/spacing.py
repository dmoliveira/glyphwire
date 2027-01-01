"""Post-hoc check: does removing internal ASCII spaces recover a legal response?"""

import json
from collections import Counter

from glyphwire._json import load

from .letters import parse, plans
from .study import OUT, batches


def inspect():
    result = []
    for line, p in zip((OUT / "letters.jsonl").read_text().splitlines(), plans(), strict=True):
        r = load(line)
        if not p.items() <= r.items():
            raise ValueError("schedule")
        sites = batches()[int(p["task"]) - 1]
        menus = [[x["choices"]] for _, x in sites]
        rows = [[None] * 4 + v for v in menus]
        raw = r["reply"]
        stripped = raw.strip(" \t\r\n").replace(" ", "")
        answers = parse(stripped, rows)
        reason = "valid" if answers else ("length" if len(stripped) != len(rows) else "choice")
        states = (
            ["invalid"] * len(rows)
            if answers is None
            else [
                "abstain" if x is None else "correct" if x == s["truth"] else "wrong"
                for x, (_, s) in zip(answers, sites, strict=True)
            ]
        )
        result.append(
            dict(
                **p,
                original_valid=parse(raw, rows) is not None,
                after=reason,
                sites=Counter(states),
            )
        )
    return dict(
        trials=result,
        totals=sum((r["sites"] for r in result), Counter()),
        outcomes=Counter(r["after"] for r in result),
    )


if __name__ == "__main__":
    print(json.dumps(inspect(), indent=2))
