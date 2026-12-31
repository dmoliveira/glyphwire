"""Balanced replication on a smaller Git history. No source files are opened."""

import argparse
from itertools import permutations
from pathlib import Path
from random import Random

from .study import KINDS, WINDOWS, collect, run

OTHER = "84cc3c14fa1e10182adaced856e003406ccd250d"
EXTRA = 10
NAME = "transfer.jsonl"
ARMS = ("plain", "bytes", "fixed")


def tasks(repo):
    return collect() + collect(repo, OTHER, EXTRA)


def schedule():
    rng = Random(201131)
    keys = list(range((WINDOWS + EXTRA) * len(KINDS)))
    orders = list(permutations(ARMS))
    ranks = {key: rng.sample(orders, len(orders)) for key in keys}
    for i in range(len(orders)):
        rng.shuffle(keys)
        for rev in (0, 1):
            for key in keys[::-1] if rev else keys:
                arms = ranks[key][i]
                for pos, arm in enumerate(arms[::-1] if rev else arms):
                    yield dict(key=key, rep=i * 2 + rev, pos=pos, arm=arm)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    run(args.directory / NAME, tasks(args.repo), schedule, ARMS)
