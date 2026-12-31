"""Matched wall time for the two local-only controls, with zero model calls."""

import argparse
import hashlib
import json
from random import Random
from time import perf_counter_ns

from bench import stats
from glyphwire._json import dump

from .compiled import bind
from .shared import shared
from .study import RUNS
from .tasks import ROOT, cases, expected
from .transfer import DIGEST, NAME, groups

DEST = "local.jsonl"
HASH = "7c47f04eebc483c95d979d8395ff4793fe0e0f4a1a982c5a697ce34e8a5d0496"


def fixtures():
    for key, source, items in cases():
        yield "development", key, 0, source, [(q, s) for _, q, s in items]
    raw = (ROOT / NAME).read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("different source")
    for line in raw.splitlines():
        row = json.loads(line)
        for i, group in enumerate(groups(row)):
            yield "transfer", str(row["run"]), i, row, [(q, s) for s, q in group]


def measure():
    tasks = list(fixtures())
    rng = Random(28297)
    rng.shuffle(tasks)
    orders = {(key, i): rng.sample(("separate", "shared"), 2) for _, key, i, _, _ in tasks}
    for rep, sweep in enumerate((tasks, reversed(tasks))):
        for cohort, key, i, source, items in sweep:
            qs = tuple(q for q, _ in items)
            methods = orders[key, i]
            previous = None
            for pos, arm in enumerate(methods if rep == 0 else reversed(methods)):
                method = bind if arm == "separate" else shared
                start = perf_counter_ns()
                batch = method(source, qs)
                vector = batch.vector
                results = batch.verify(vector, qs, source["response"])
                elapsed = perf_counter_ns() - start
                if previous is not None and (vector, results) != previous:
                    raise ValueError("delivery mismatch")
                for (_, state), value, choice in zip(items, results, batch.states, strict=True):
                    if choice not in (None, state) or (
                        value is not None and value != expected(source, state)
                    ):
                        raise ValueError("incorrect list")
                previous = (vector, results)
                yield dict(
                    cohort=cohort,
                    task_id=key,
                    index=i,
                    rep=rep,
                    pos=pos,
                    arm=arm,
                    vector=vector,
                    elapsed_ns=elapsed,
                )


def report(path):
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if path.parent == ROOT and digest != HASH:
        raise ValueError("changed local measurements")
    print("digest", digest)
    records = {}
    for line, fresh in zip(raw.splitlines(), measure(), strict=True):
        row = json.loads(line)
        ns = row.pop("elapsed_ns")
        fresh.pop("elapsed_ns")
        if row != fresh or type(ns) is not int or ns < 1:
            raise ValueError("bad timing or metadata")
        key = tuple(row[k] for k in ("cohort", "task_id", "index", "rep"))
        records.setdefault(key, {})[row["arm"]] = row | dict(elapsed_seconds=ns / 1e9)
    for group in ("development", "transfer"):
        pairs = [(v["separate"], v["shared"]) for k, v in records.items() if k[0] == group]
        totals = []
        for col in (0, 1):
            times = [1000 * p[col]["elapsed_seconds"] for p in pairs]
            totals.append(sum(times))
            print(
                group,
                col,
                len(times),
                "total ms",
                round(sum(times), 3),
                "p50 p95 p99 ms",
                *[round(stats.percentile(times, q), 4) for q in (0.5, 0.95, 0.99)],
            )
        print(
            "time saving",
            stats.saving(*totals),
            stats.interval(pairs),
            "faster",
            sum(a["elapsed_seconds"] > b["elapsed_seconds"] for a, b in pairs),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    path = (RUNS if args.run else ROOT) / DEST
    if args.run:
        RUNS.mkdir(parents=True, exist_ok=True)
        with path.open("x") as out:
            for observation in measure():
                out.write(dump(observation) + "\n")
    report(path)
