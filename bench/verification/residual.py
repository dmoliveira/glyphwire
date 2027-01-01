"""Exploratory follow-up. Resolve visible names locally before a single fresh model call."""

import sys
from pathlib import Path
from time import perf_counter

from glyphwire._json import dump, load

from .study import cases, connected, evidence, infer, schedule, visible_name


def route(rows):
    labels = []
    rest = []
    for row in rows:
        name = visible_name(row[7])
        if name not in row[4]:
            name = None
            rest.append(row)
        labels.append(name)
    return labels, rest


def main(path):
    plans = list(schedule())
    inputs = {k: evidence(b) for k, b in cases().items()}
    done = [load(s) for s in path.read_text().splitlines()] if path.exists() else []
    if len(done) > len(plans) or any(
        not p.items() <= r.items() for p, r in zip(plans, done, strict=False)
    ):
        raise ValueError("schedule drift")
    with connected() as client, path.open("a") as out:
        for p in plans[len(done) :]:
            start = perf_counter()
            _, rest = route(inputs[p["task"]])
            routing = perf_counter() - start
            if not rest:
                raise ValueError("expected a nonempty residual batch")
            result, _ = infer(client, p["model"], rest)
            print(dump(dict(**p, first=result, routing=routing)), file=out, flush=True)
            print(p, len(rest), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
