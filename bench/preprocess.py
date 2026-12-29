"""Measure warm tool-output preparation from the same in-memory rows."""

import argparse
import json
import platform
import random
import time
from pathlib import Path

from glyphwire import columns, counter, optimize, restore
from glyphwire._json import dump

from .records import cases
from .stats import percentile

FORMATS = ("raw", "direct", "auto")


def summarize(rows):
    times = {}
    for arm in FORMATS:
        matching = [r for r in rows if r["arm"] == arm]
        times[arm] = {}
        for measure in ["wall_ns", "cpu_ns"]:
            values = [row[measure] / 1000 for row in matching]
            times[arm][measure.replace("_ns", "_us")] = {
                f"p{q}": round(percentile(values, q / 100), 3) for q in (50, 95, 99)
            }
    return times


def run(cycles):
    if cycles < 1:
        raise ValueError("cycles must be positive")
    data = cases(12, 767, ["checks", "offices"], 0)
    count = counter()
    funcs = {"raw": dump, "direct": columns, "auto": lambda x: optimize(dump(x), count).text}
    targets = {}
    for t in data:
        expected = columns(t.rows)
        if expected != funcs["auto"](t.rows) or dump(restore(expected)) != dump(t.rows):
            raise ValueError("expected equivalent output")
        targets[t.key] = expected
    rng = random.Random(198)
    rows = []
    for cycle in range(cycles):
        rng.shuffle(data)
        for t in data:
            arms = list(FORMATS)
            rng.shuffle(arms)
            for direction in (0, 1):
                for arm in arms[:: (-1 if direction else 1)]:
                    encode = funcs[arm]
                    before = time.perf_counter_ns()
                    cpu = time.process_time_ns()
                    output = encode(t.rows)
                    cpu = time.process_time_ns() - cpu
                    wall = time.perf_counter_ns() - before
                    if arm != "raw" and output != targets[t.key]:
                        raise ValueError("unexpected payload")
                    rows.append(
                        dict(
                            task=t.key,
                            cycle=cycle,
                            reverse=direction,
                            arm=arm,
                            wall_ns=wall,
                            cpu_ns=cpu,
                        )
                    )
    return {
        "python": platform.python_version(),
        "platform": platform.system() + " " + platform.release() + " " + platform.machine(),
        "cycles": cycles,
        "encoding": "o200k_base",
        "seed": 198,
        "summary": summarize(rows),
        "observations": rows,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cycles", type=int, default=2)
    p.add_argument("--out", type=Path)
    opts = p.parse_args()
    result = run(opts.cycles)
    if opts.out:
        with opts.out.open("x") as f:
            json.dump(result, f, separators=(",", ":"))
            f.write("\n")
    print(json.dumps(result["summary"], indent=2))
