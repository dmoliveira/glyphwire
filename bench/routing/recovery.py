"""Post-hoc framing experiment. Never changes the live observations."""

import json

from glyphwire._json import dump, load

from .report import fixture
from .study import OUT, decode


def normalize(text, rows):
    try:
        values = load(text)
    except (ValueError, TypeError):
        return None
    if type(values) is not list or len(values) != len(rows):
        return None
    trimmed = []
    for row in values:
        if type(row) is not list or not all(type(s) is str for s in row):
            return None
        trimmed.append([s.strip(" \t") for s in row])
    candidate = dump(trimmed)
    return candidate if decode(candidate, rows) is not None else None


def audit():
    results = []
    for line in (OUT / "trials.jsonl").read_text().splitlines():
        r = load(line)
        if len(r["attempts"]) == 1:
            continue
        job = fixture(r["task"], r["arm"])
        raw, retry = r["attempts"]
        candidate = normalize(raw["reply"], job.pending)
        results.append(
            dict(
                task=r["task"],
                model=r["model"],
                arm=r["arm"],
                accepted=candidate is not None,
                exact=candidate is not None and job.finish(candidate)["passed"],
                retry_tokens=sum(n for n, _ in retry["steps"]) + retry["output"],
            )
        )
    return results


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
