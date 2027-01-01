"""Separate visible reply size from the request-level usage reported by Codex."""

import json

from glyphwire._json import load

from ..vocabulary.codec import costs
from . import references
from .data import OUT


def audit():
    rows = []
    raw = (OUT / "references.jsonl").read_text().splitlines()
    for (p, page), line in zip(references.schedule(), raw, strict=True):
        r = load(line)
        if not p.items() <= r.items():
            raise ValueError("schedule drift")
        arm = r["arm"]
        question = references.prompt(p["target"], arm)
        result = references.provide(page, arm)[0]
        rows.append(
            dict(
                **p,
                labels=len(page.labels),
                answer_length=len(r["answer"] or []),
                input=sum(x for x, _ in r["steps"]),
                output=r["output"],
                question=costs(question),
                tool=costs(result),
                reply=costs(r["reply"]),
            )
        )
    totals = {}
    for arm in references.ARMS:
        rs = [r for r in rows if r["arm"] == arm]
        totals[arm] = {
            k: [sum(r[k][i] for r in rs) for i in (0, 1)] for k in ("question", "tool", "reply")
        }
        totals[arm].update({k: sum(r[k] for r in rs) for k in ("input", "output")})
    return dict(encodings=["o200k_base", "cl100k_base"], totals=totals, rows=rows)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
