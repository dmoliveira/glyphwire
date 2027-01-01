"""Score context experiment and check whether model agreement catches misses."""

import json

from glyphwire._json import load

from ..dispatch.report import compare
from .context import schedule
from .report import score, table
from .scan import OUT
from .study import ARMS, MODELS, batches, plan


def analyze():
    trials = []
    for file, plans in [("trials", plan()), ("context", schedule())]:
        for line, p in zip((OUT / f"{file}.jsonl").read_text().splitlines(), plans, strict=True):
            r = load(line)
            if not p.items() <= r.items():
                raise ValueError("schedule")
            trials.append(score(r))
    arms = (*ARMS, "context")
    checks = {}
    for arm in arms:
        accepted = wrong = 0
        errors = []
        for i, batch in enumerate(batches(), 1):
            a, b = [r for r in trials if r["task"] == str(i) and r["arm"] == arm]
            for j, (_, record) in enumerate(batch):
                x, y = a["predictions"][j], b["predictions"][j]
                if x is not None and x == y:
                    accepted += 1
                    wrong += int(x != record["truth"])
                if x != record["truth"] or y != record["truth"]:
                    errors.append(
                        dict(
                            batch=i,
                            index=j,
                            file=record["file"],
                            line=record["line"],
                            expected=record["truth"],
                            answers={a["model"]: x, b["model"]: y},
                        )
                    )
        checks[arm] = dict(agreed=accepted, wrong=wrong, errors=errors)
    return dict(
        totals=table(trials, arms),
        models={m: table([r for r in trials if r["model"] == m], arms) for m in MODELS},
        comparison=compare(trials, "all", "context"),
        agreement=checks,
    )


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2))
