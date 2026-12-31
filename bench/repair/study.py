"""Run isolated, read-only Codex trials. Each proposal selects a prebuilt variant."""

import argparse
from itertools import permutations
from pathlib import Path
from random import Random

from bench.evidence.client import MODELS, connected
from glyphwire._json import dump

from .experiment import FORMATS, fixtures

OUT = Path("results/repair")


def schedule(data):
    rng = Random(93217)
    keys = list(data)
    rng.shuffle(keys)
    orders = list(permutations(FORMATS))[:3]
    orders += rng.sample(orders, 2)
    orders += [order[::-1] for order in orders]
    rng.shuffle(orders)
    for i, (key, order) in enumerate(zip(keys, orders, strict=True)):
        for model in MODELS if i % 2 == 0 else MODELS[::-1]:
            for pos, arm in enumerate(order if model == MODELS[0] else order[::-1]):
                yield dict(model=model, task_id=key, pos=pos, arm=arm)


def run(path):
    data = fixtures()
    with path.open("x", buffering=1) as out, connected() as client:
        for i, t in enumerate(schedule(data), 1):
            case = data[t["task_id"]]
            result = client.trial(
                t["model"], case.prompt, lambda c=case, a=t["arm"]: c.present(a), repair=True
            )
            out.write(dump(t | result) + "\n")
            print(i, t, result["seconds"], result["calls"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    run(parser.parse_args().path)
