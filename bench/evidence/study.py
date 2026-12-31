"""Paired model calls on a fixed set of project histories."""

import argparse
from itertools import permutations
from pathlib import Path
from random import Random

from bench.windows.report import SOURCE
from bench.windows.study import collect, digest
from glyphwire._json import dump

from .client import MODELS, connected

WINDOWS = (0, 4, 6, 7, 11, 13)
ARMS = ("full", "filtered", "bits")
OUT = Path("results/evidence")
PROMPT = """Call review once. For each exact path in the given order return [first step differing from the common base, number of individual commits touching it, last step touching it]. Steps 1 through 8, oldest first. Use 0 for any missing value. Reply only with the JSON array of six triples. Paths: """


def cases():
    data = collect()
    if digest(data) != SOURCE:
        raise ValueError("changed Git source")
    for w in WINDOWS:
        review, activity = data[w * 3 + 1 : w * 3 + 3]
        paths = set().union(*activity)
        rng = Random(431 + w)
        pool = sorted(paths)
        rng.shuffle(pool)
        patterns = {}
        for path in pool:
            pattern = tuple(path in row for row in activity)
            patterns.setdefault(pattern, path)
        many = [v for k, v in patterns.items() if sum(k) > 1]
        once = [v for k, v in patterns.items() if sum(k) == 1]
        chosen = many[:3] + once[:2]
        if len(chosen) != 5:
            raise ValueError("insufficient diversity")
        absent = chosen[0] + "s"
        if absent in paths or any(absent in row for row in review):
            raise ValueError("absent path exists")
        chosen.append(absent)
        rng.shuffle(chosen)
        yield w, (chosen, review, activity)


def expected(case):
    names, review, activity = case
    result = []
    for name in names:
        first = next((i for i, row in enumerate(review, 1) if name in row), 0)
        hits = [i for i, row in enumerate(activity, 1) if name in row]
        result.append([first, len(hits), max(hits, default=0)])
    return result


def evidence(case, arm):
    names, review, activity = case
    if arm == "bits":
        return dump(
            {
                "format": "One pair per requested path in order. First string = differs from common base, second = touched by individual commit. Each string has steps 1 to 8 from left to right, 1=yes, 0=no.",
                "pairs": [
                    [
                        "".join("1" if p in row else "0" for row in table)
                        for table in (review, activity)
                    ]
                    for p in names
                ],
            }
        )
    if arm not in ("full", "filtered"):
        raise ValueError("unknown format")

    def lists(rows):
        if arm == "full":
            return rows
        return [[p for p in row if p in names] for row in rows]

    return dump(
        {
            "format": "Eight path lists per field in step order. Complete for the requested paths.",
            "differs_from_common_base": lists(review),
            "touched_by_individual_commit": lists(activity),
        }
    )


def schedule():
    rng = Random(18137)
    windows = list(WINDOWS)
    rng.shuffle(windows)
    orders = list(permutations(ARMS))
    rng.shuffle(orders)
    for i, w in enumerate(windows):
        for model in MODELS if i % 2 == 0 else MODELS[::-1]:
            order = orders[i] if model == MODELS[0] else orders[i][::-1]
            for pos, arm in enumerate(order):
                yield dict(task_id=w, model=model, pos=pos, arm=arm)


def run(path):
    fixtures = dict(cases())
    with path.open("x", buffering=1) as out, connected() as client:
        for i, trial in enumerate(schedule(), 1):
            case = fixtures[trial["task_id"]]
            result = client.trial(
                trial["model"],
                PROMPT + dump(case[0]),
                lambda t=trial, c=case: evidence(c, t["arm"]),
            )
            out.write(dump(trial | result) + "\n")
            print(i, trial, result["seconds"], result["calls"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    run(parser.parse_args().path)
