"""Compare two independently encoded packet sets before scoring any models."""

import argparse
import hashlib
import json
from pathlib import Path

from .controls import ARMS, ROOT


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def compare(first, second, layouts=None):
    out = {}
    for layout in layouts or ARMS:
        arms = ARMS[layout]

        def load(folder, name=layout):
            return [
                json.loads(line) for line in (folder / f"{name}.jsonl").read_text().splitlines()
            ]

        a, b = load(first), load(second)
        report = {arm: {} for arm in arms}
        for x, y in zip(a, b, strict=True):
            if any(x[k] != y[k] for k in ("input_sha256", "task", "detected")):
                raise ValueError("different source inputs")
            for arm in arms:
                old, new = x["texts"][arm], y["texts"][arm]
                if old == new:
                    continue
                report[arm][x["task"]] = {
                    "output_sha256": [digest(old), digest(new)],
                    "same_line_multiset": sorted(old.splitlines()) == sorted(new.splitlines()),
                }
        out[layout] = {"n": len(a), "differences": report}
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("second", type=Path)
    p.add_argument("--first", type=Path, default=ROOT)
    p.add_argument("--out", type=Path)
    p.add_argument("--layouts", nargs="+", choices=list(ARMS))
    args = p.parse_args()
    output = json.dumps(compare(args.first, args.second, args.layouts), indent=2) + "\n"
    if args.out:
        with args.out.open("x") as stream:
            stream.write(output)
    else:
        print(output, end="")
