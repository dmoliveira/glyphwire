"""Grade each attempt against held-out checks only after both blocks are complete."""

import sys
from pathlib import Path

from glyphwire._json import dump, load

from ..upstream.patches import identity
from .checks import check
from .guest import Engine
from .ledger import jobs, outcome, require


def grade(live, out, recheck=False):
    rows = [r for job in jobs(live.read_text()) for r in job]
    engine = Engine()
    done = list(map(load, out.read_text().splitlines())) if out.exists() else []
    require(len(done) <= len(rows), "extra old grades")
    with out.open("a") as stream:
        for i, row in enumerate(rows):
            k = row["task"]
            bind = dict(job=row["job"], attempt=row["attempt"], reply_hash=identity(row["reply"]))
            if i < len(done):
                require(bind.items() <= done[i].items(), "grade resume")
                outcome(done[i], k, row["reply"], True)
                continue
            if recheck:
                guard = check(engine, k, row["reply"])
                require(guard.items() <= row.items(), "gate drift")
            result = check(engine, k, row["reply"], True)
            print(dump(bind | result), file=stream, flush=True)
            print(i + 1, k, result["check"], result["failed"], flush=True)


if __name__ == "__main__":
    grade(Path(sys.argv[1]), Path(sys.argv[2]), "--recheck" in sys.argv)
