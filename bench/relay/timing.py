"""Local framing microbenchmark. No model, filesystem or network inside each timer."""

import json
import platform
from time import perf_counter_ns, process_time_ns

from ..stats import percentile
from .sweep import choose, price
from .transfer import pages, send
from .wire import Ticket

ARMS = ("L", "P", "auto", "selected")
ROUNDS = 12


def trial(p, arm):
    if arm == "selected":
        arm = "L" if len(p.labels) <= 2 else "P"
    elif arm == "auto":
        t = Ticket(p.stream, 1, p.index, len(p.ids))
        arm = choose(t, p.labels)
    send(p, arm)


def measure():
    snapshots = [p for p, _ in pages()[0]]
    for p in snapshots:
        for arm in ARMS:
            trial(p, arm)
    samples = {k: [] for k in ARMS}
    blocks = []
    for i in range(ROUNDS):
        offset = i % len(ARMS)
        for arm in ARMS[offset:] + ARMS[:offset]:
            price.cache_clear()
            costs = []
            for page in snapshots:
                start = perf_counter_ns()
                cpu = process_time_ns()
                trial(page, arm)
                process = process_time_ns() - cpu
                costs.append([perf_counter_ns() - start, process])
            samples[arm].extend(costs)
            blocks.append(dict(round=i, arm=arm, ns=costs))
    totals = {
        arm: {
            key: {
                f"p{q}": round(percentile([t[j] for t in times], q / 100) / 1000, 2)
                for q in (50, 95, 99)
            }
            for j, key in enumerate(("wall_us", "cpu_us"))
        }
        for arm, times in samples.items()
    }
    return dict(
        python=platform.python_version(),
        system=platform.system(),
        machine=platform.machine(),
        rounds=ROUNDS,
        pages=len(snapshots),
        totals=totals,
        blocks=blocks,
    )


if __name__ == "__main__":
    print(json.dumps(measure(), separators=(",", ":")))
