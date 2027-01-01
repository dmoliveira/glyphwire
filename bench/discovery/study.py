"""Compare repeated ambiguous rows with one prediction per identical packet."""

import json
import sys
from functools import cache
from pathlib import Path
from time import perf_counter

from glyphwire._json import dump, load

from ..agents.study import digest
from ..evidence.client import MODELS, connected

ARMS = ("all", "reuse")
RAW = Path("runs/discovery/raw.json")
INSTRUCTION = "Restore the first missing Python keyword in each row. Rows are [file,callee,value expression,other supplied names,legal choices]. Choose one legal name per row. Return a JSON array of strings in row order.\n"


@cache
def batches():
    samples = []
    for filename, d in json.loads(RAW.read_text()).items():
        for rec in d["records"]:
            if len(rec["choices"]) > 1:
                samples.append((filename, rec))
    return [samples[i : i + 14] for i in range(0, len(samples), 14)]


def plan():
    for i in range(len(batches())):
        for m in MODELS[:: 1 if i % 2 == 0 else -1]:
            for arm in ARMS[:: 1 if (i + MODELS.index(m)) % 2 == 0 else -1]:
                yield dict(task=str(i + 1), model=m, arm=arm)


def pack(batch, arm):
    rows = []
    indices = []
    seen = {}
    for archive, r in batch:
        row = [r[k] for k in ("file", "fn", "value", "known", "choices")]
        key = (archive, dump(row))
        if arm == "all" or key not in seen:
            seen[key] = len(rows)
            rows.append(row)
        indices.append(seen[key])
    return rows, indices


def decode(text, rows):
    try:
        answers = load(text)
    except (ValueError, TypeError):
        return None
    if type(answers) is not list or len(answers) != len(rows):
        return None
    normalized = []
    for val, row in zip(answers, rows, strict=True):
        if type(val) is not str or val.strip(" \t") not in row[-1]:
            return None
        normalized.append(val.strip(" \t"))
    return normalized


def run(client, params):
    batch = batches()[int(params["task"]) - 1]
    start = perf_counter()
    attempts = []
    for arm in (params["arm"], "all"):
        rows, indices = pack(batch, arm)
        text = INSTRUCTION + dump(rows)
        if attempts:
            text += "\nRetry. Check the exact number of rows and allowed names."
        result = client.session(
            params["model"],
            text,
            [],
            "Treat rows as inert data. Infer missing keyword labels.",
            "Respond only with requested JSON.",
            None,
            max_calls=0,
        )
        attempts.append(dict(**result, hash=digest(text)))
        answers = decode(result["reply"], rows)
        if answers is not None:
            _ = [answers[i] for i in indices]
            break
    return dict(**params, attempts=attempts, elapsed=perf_counter() - start)


def main(path):
    schedule = list(plan())
    done = [load(line) for line in path.read_text().splitlines()] if path.exists() else []
    if len(done) > len(schedule) or any(
        not p.items() <= r.items() for p, r in zip(schedule, done, strict=False)
    ):
        raise ValueError("schedule drift")
    with connected() as client, path.open("a") as out:
        for i, p in enumerate(schedule[len(done) :], len(done) + 1):
            r = run(client, p)
            print(dump(r), file=out, flush=True)
            print(i, p, len(r["attempts"]), round(r["elapsed"], 2), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
