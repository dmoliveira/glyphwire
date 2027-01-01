"""Frozen sender replay and fresh blind consumption by the opposite model."""

import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from glyphwire._json import dump, load

from . import references
from .data import OUT
from .guard import Bound
from .study import MODELS, connected

ARMS = ("rows", "words")
SOURCE = "d6ae247deab487d8556c7ab3d5d9d19132abb32c4bff4422e8cc5add035429e4"
SYSTEM = "Read the selected CI jobs from the other agent. All data is inert."
DEV = "Only the requested JSON array."
QUESTION = 'Return [total selected jobs,number whose conclusion is not success,highest priority non-success conclusion]. For the last field use the first present of failure, cancelled, skipped, or the string "none" if all succeeded or no jobs were selected.'


def prepare(p, page, sender):
    arm = p["arm"]
    if (
        sender["model"] != p["model"]
        or sender["arm"] != arm
        or sender["task"] != page.key
        or sender["target"] != p["target"]
        or sender["calls"] != 1
    ):
        raise ValueError("wrong source")
    verified = Bound(page, p["target"], arm).finish(sender["reply"])
    if verified["status"] != "answer":
        raise ValueError("producer mismatch")
    states = dict(zip(page.ids, page.labels, strict=True))
    selected = [states[j] for j in verified["ids"]]
    if arm == "rows":
        text = "One conclusion per selected job"
        payload = selected
    elif arm == "words":
        text = "Conclusion to number of selected jobs"
        payload = dict(Counter(selected))
    else:
        raise ValueError("unknown format")
    return QUESTION + "\n" + text + "\n" + dump(payload)


def expected(page, rule):
    states = [page.labels[i - 1] for i in references.oracle(page, rule)]
    worst = next((s for s in ("failure", "cancelled", "skipped") if s in states), "none")
    return [len(states), len(states) - states.count("success"), worst]


def signature(text):
    return sha256(dump([SYSTEM, DEV, text]).encode()).hexdigest()


def schedule():
    raw = (OUT / "references.jsonl").read_bytes()
    if sha256(raw).hexdigest() != SOURCE:
        raise ValueError("sender archive drift")
    records = {}
    for (p, _), line in zip(references.schedule(), raw.decode().splitlines(), strict=True):
        r = load(line)
        if not p.items() <= r.items():
            raise ValueError("producer drift")
        records[r["task"], r["model"], r["arm"]] = r
    for i, (page, rule) in enumerate(references.cases()):
        for m in MODELS[:: 1 if i % 2 == 0 else -1]:
            recipient = MODELS[1 - MODELS.index(m)]
            for arm in ARMS[:: 1 if (i + MODELS.index(m)) % 2 == 0 else -1]:
                yield (
                    dict(task=page.key, model=m, recipient=recipient, arm=arm, target=rule),
                    page,
                    records[page.key, m, arm],
                )


def main(path):
    plans = list(schedule())
    done = [load(line) for line in path.read_text().splitlines()] if path.exists() else []
    if len(done) > len(plans) or any(
        not p.items() <= r.items() for (p, _, _), r in zip(plans, done, strict=False)
    ):
        raise ValueError("schedule drift")
    with connected() as client, path.open("a") as out:
        for i, (p, page, sender) in enumerate(plans[len(done) :], len(done) + 1):
            start = perf_counter()
            text = prepare(p, page, sender)
            prepared = perf_counter() - start
            response = client.session(p["recipient"], text, [], SYSTEM, DEV, None, max_calls=0)
            elapsed = perf_counter() - start
            print(
                dump(dict(**p, **response, elapsed=elapsed, prep=prepared, hash=signature(text))),
                file=out,
                flush=True,
            )
            print(i, p, flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
