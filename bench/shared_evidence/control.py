"""Explore output letters and the cost of requiring two matching predictions."""

import json
from collections import Counter

from glyphwire._json import load

from ..dispatch.report import compare
from .letters import plans
from .report import score, table
from .study import ARMS, MODELS, OUT, batches, evidence, schedule


def analyze():
    batch = batches()
    packets = [evidence(b) for b in batch]
    rows = []
    for fname, cases in (("trials", schedule()), ("letters", plans())):
        for p, line in zip(cases, (OUT / f"{fname}.jsonl").read_text().splitlines(), strict=True):
            r = load(line)
            if not p.items() <= r.items():
                raise ValueError("schedule drift")
            i = int(p["task"]) - 1
            rows.append(score(r, packets[i], [s["truth"] for _, s in batch[i]]))
    paired = {(r["model"], r["task"], r["arm"]): r for r in rows}
    agreement = {}
    changes = Counter()
    exceptions = []
    for arm in ("adaptive", "letters"):
        tally = Counter(correct=0, wrong=0, review=0)
        for r in rows:
            if r["arm"] != "flat":
                continue
            match = paired[r["model"], r["task"], arm]
            tally["tokens"] += r["tokens"] + match["tokens"]
            tally["requests"] += r["turns"] + match["turns"]
            for j, (x, y) in enumerate(zip(r["answers"], match["answers"], strict=True)):
                if x is not None and x == y:
                    tally[r["states"][j]] += 1
                else:
                    tally["review"] += 1
                if arm == "letters":
                    before, after = r["states"][j], match["states"][j]
                    changes[before + "-" + after] += 1
                    ref = batch[int(r["task"]) - 1][j][1]
                    if after != "correct" or ref["fn"] == "unwrap_wrapped_function":
                        exceptions.append(
                            dict(
                                model=r["model"],
                                file=ref["file"],
                                line=ref["line"],
                                expected=ref["truth"],
                                actual=y,
                                state=after,
                            )
                        )
        agreement[arm] = tally
    arms = (*ARMS, "letters")
    return dict(
        totals=table(rows, arms),
        models={m: table([r for r in rows if r["model"] == m], arms) for m in MODELS},
        comparison=compare(rows, "flat", "letters"),
        agreement=agreement,
        transitions=changes,
        exceptions=exceptions,
    )


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2))
