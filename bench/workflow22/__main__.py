"""Inspect an archived repair and optional source response offline."""

import argparse

from .cases import OUT, read
from .study import GUIDE, SYSTEM, records, request


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--job", type=int, choices=range(1, 49), default=1)
    ap.add_argument("--source", action="store_true")
    args = ap.parse_args()
    print(SYSTEM, GUIDE, sep="\n")
    previous = None
    for r, g in zip(records(OUT / "live.jsonl"), records(OUT / "grades.jsonl"), strict=True):
        if r["job"] != args.job:
            continue
        print(r["key"], r["model"], r["arm"], "attempt", r["attempt"])
        prompt, src = request(r, previous)
        print(prompt)
        if args.source and r["calls"]:
            print(src)
        print("Reply", r["reply"])
        print("Live", r["error"] or "pass")
        print("Reserved", g["error"] or "pass")
        previous = r
    row = read("summary")["rows"][args.job - 1]
    print(
        row["tokens"], "tokens", row["turns"], "turns", round(row["elapsed_seconds"], 2), "seconds"
    )


if __name__ == "__main__":
    main()
