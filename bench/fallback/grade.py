"""Grade each attempt against held-out checks only after both blocks are complete."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from glyphwire._json import dump, load

from ..upstream.patches import identity
from .checks import check
from .guest import Engine
from .ledger import jobs, outcome, require


def bind(row):
    return dict(job=row["job"], attempt=row["attempt"], reply_hash=identity(row["reply"]))


def grade(live, out, recheck=False, workers=3):
    rows = [r for job in jobs(live.read_text()) for r in job]
    done = list(map(load, out.read_text().splitlines())) if out.exists() else []
    require(len(done) <= len(rows), "extra old grades")
    for i, old in enumerate(done):
        row = rows[i]
        require(bind(row).items() <= old.items(), "grade resume")
        outcome(old, row["task"], row["reply"], True)
    if len(done) == len(rows):
        return
    engine = Engine()

    def evaluate(row):
        # Only the immutable Wasm module is shared. Every check instantiates
        # its own store, linker, output buffers and disposable source copy.
        k = row["task"]
        if recheck:
            guard = check(engine, k, row["reply"])
            require(guard.items() <= row.items(), "gate drift")
        return bind(row) | check(engine, k, row["reply"], True)

    with out.open("a") as stream, ThreadPoolExecutor(max_workers=workers) as pool:
        for i, result in enumerate(pool.map(evaluate, rows[len(done) :]), len(done)):
            print(dump(result), file=stream, flush=True)
            print(i + 1, rows[i]["task"], result["check"], result["failed"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("live", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--recheck", action="store_true")
    ap.add_argument("--workers", type=int, choices=(1, 2, 3), default=3)
    args = ap.parse_args()
    grade(args.live, args.out, args.recheck, args.workers)
