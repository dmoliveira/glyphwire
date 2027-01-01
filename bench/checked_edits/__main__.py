"""Explore a matched repair offline. No generated code is executed."""

import argparse
import difflib
from collections import defaultdict

from .cases import calls
from .protocol import PINS, decode, message
from .sources import OUT, read
from .trial import records


def details():
    live = records(OUT / "live.jsonl")
    grades = records(OUT / "grades.jsonl")
    refs = read("reference")
    data = defaultdict(list)
    for live_index, (row, g) in enumerate(zip(live, grades, strict=False)):
        job, key = row["job"], row["task"]
        before = PINS[key]["before"]["body"]
        patch = None
        if row["patch"]:
            body, _ = decode(key, row["view"], row["reply"])
            patch = "\n".join(
                difflib.unified_diff(before.splitlines(), body.splitlines(), n=2, lineterm="")
            )

        def misses(out, offset, task=key):
            if out["observed"] is None:
                return []
            return [
                dict(
                    case=calls(task)[i + offset],
                    expected=refs[task]["fixed"][i + offset],
                    actual=out["observed"][i],
                )
                for i in out["failed"]
            ]

        previous = live[live_index - 1] if row["attempt"] == 2 else None
        data[job].append(
            dict(
                view=row["view"],
                attempt=row["attempt"],
                input=sum(x[0] for x in row["steps"]),
                output=row["output"],
                status=row["status"],
                normalized=row["normalized"],
                reply=row["reply"],
                diff=patch,
                local=misses(row, 0),
                reserved=misses(g, 7),
                check=row["check"],
                grade=g["check"],
                prompt=message(key, row["view"], refs[key], previous),
            )
        )
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", type=int, default=3)
    parser.add_argument("--prompt", action="store_true")
    parser.add_argument("--matched", action="store_true")
    args = parser.parse_args()
    info = read("summary")["rows"]
    if not 1 <= args.job <= len(info):
        parser.error("job outside the study")
    ref = info[args.job - 1]
    data = details()
    for row in info:
        if row["job"] != ref["job"] and not (args.matched and row["id"] == ref["id"]):
            continue
        print(
            "JOB",
            row["job"],
            "·",
            row["task"],
            row["arm"],
            row["model"],
            "·",
            row["tokens"],
            "tokens ·",
            round(row["elapsed"], 3),
            "seconds",
        )
        for r in data[row["job"]]:
            if args.prompt:
                print(*r["prompt"], sep="\n")
            print("Attempt", r["attempt"], r["view"], r["reply"])
            if r["diff"]:
                print(r["diff"])
            for label, k in (("Live", "local"), ("Held out", "reserved")):
                for f in r[k]:
                    print(label, f["case"], "expected", f["expected"], "observed", f["actual"])
            print(r["status"], r["check"], r["grade"])
        print("PASS" if row["passed"] else "FAIL")


if __name__ == "__main__":
    main()
