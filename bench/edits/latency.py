"""Replay literal replies through the read-only preview API, excluding guest execution."""

import difflib
import json
import sys
from pathlib import Path
from time import perf_counter_ns

from ..stats import percentile
from .preview import prepare, preview
from .protocol import PINS, decode
from .trial import records, require


def fixture(key):
    p = PINS[key]
    symbol = p["symbol"]
    header = "class " + symbol.split(".")[0] + ":\n" if "." in symbol else ""
    return header + p["before"]["body"] + "\n", symbol, header


def inspect(row):
    source, name, _ = fixture(row["task"])
    start = perf_counter_ns()
    request = prepare(source, name)[0]
    sent = perf_counter_ns()
    try:
        result = preview(source, name, request["binding"], row["reply"])
    except (ValueError, RecursionError, OverflowError, SyntaxError):
        result = None
    stop = perf_counter_ns()
    item = dict(job=row["job"], send_ns=sent - start, preview_ns=stop - sent, ok=result is not None)
    return item, result


def replay(rows, rounds=3):
    literal = [r for r in rows if r["view"] == "literal"]
    for i in range(rounds):
        for row in literal if i % 2 == 0 else reversed(literal):
            item, result = inspect(row)
            key = row["task"]
            if result:
                source, name, header = fixture(key)
                after = header + decode(key, "literal", row["reply"])[0] + "\n"
                diff = difflib.unified_diff(
                    source.splitlines(),
                    after.splitlines(),
                    fromfile="before",
                    tofile="preview",
                    lineterm="",
                )
                require(result["diff"] == "\n".join(diff), "preview mismatch")
            require(item["ok"] == (row["patch"] is not None), "disagreement")
            yield dict(round=i + 1, **item)


def profile(rows, samples):
    subset = [r for r in rows if r["view"] == "literal"]
    schedule = [
        (i + 1, r["job"], r["patch"] is not None)
        for i in range(3)
        for r in (subset if i % 2 == 0 else reversed(subset))
    ]
    require([(s["round"], s["job"], s["ok"]) for s in samples] == schedule, "replay order")
    require(
        all(type(s[k]) is int and s[k] > 0 for s in samples for k in ("send_ns", "preview_ns")),
        "bad clock",
    )
    out = {
        "n": len(samples),
        "replies": len(subset),
        "valid": sum(bool(r["patch"]) for r in subset),
    }
    for key in ("send_ns", "preview_ns", "total"):
        values = [
            (s[key] if key != "total" else s["send_ns"] + s["preview_ns"]) / 1e6 for s in samples
        ]
        out[key] = {str(n): percentile(values, n / 100) for n in (50, 95, 99)}
    return out


if __name__ == "__main__":
    calls = records(Path(sys.argv[1]))
    samples = list(replay(calls))
    print(json.dumps(dict(summary=profile(calls, samples), samples=samples), indent=2))
