"""Replay isolated tool responses and verify typed answers against the source reports."""

import json
import sys
from collections import Counter
from pathlib import Path
from timeit import repeat
from zipfile import ZipFile

from glyphwire._json import dump, load

from ..dispatch.study import PINS, ROOT
from .operations import OUT, imports
from .study import QUERIES, answer, digest, evidence, schedule


def expected(q, data):
    op, key, *extra = q
    if op == "format":
        return sorted(p for p, v in data.items() if v["eligible"] and p.split("/")[0] == key)
    if op == "count":
        return Counter(e["code"] for item in data.values() for e in item["errors"])[key]
    if op == "module":
        modules = {
            i["module"]
            for p, i in imports(data)
            if p.startswith(key + "/") and i["name"] == extra[0]
        }
        (result,) = modules
        return result
    if op == "requires":
        (name,) = [n for n in PINS if n.startswith(key + "-")]
        with ZipFile(ROOT / name) as z:
            (path,) = [n for n in z.namelist() if n.endswith(".dist-info/METADATA")]
            return sum(
                line.startswith(b"Requires-Dist:")
                for line in z.read(path).split(b"\n\n", 1)[0].splitlines()
            )
    raise ValueError(op)


def exact(response, value):
    try:
        return dump(load(response)) == dump(value)
    except (ValueError, TypeError):
        return False


def summarize(group):
    return dict(
        n=len(group),
        correct=sum(x["correct"] for x in group),
        extra_requests=sum(x["correct"] and x["requests"] > 2 for x in group),
        tokens=sum(x["tokens"] for x in group),
        seconds=round(sum(x["seconds"] for x in group), 6),
        requests=sum(x["requests"] for x in group),
    )


def analyze(raw):
    packets = evidence()
    data = json.loads((OUT / "corpus.json").read_text())
    answers = [expected(q, data) for q in QUERIES]
    for q, rows, want in zip(QUERIES, packets, answers, strict=True):
        if answer(q, rows) != want:
            raise ValueError("direct answer mismatch")
    trials = []
    for line, plan in zip(raw.splitlines(), schedule(), strict=True):
        r = load(line.decode())
        i = plan["index"]
        if (
            not plan.items() <= r.items()
            or digest(dump(packets[i])) != r["hash"]
            or not r["steps"]
            or r["seconds"] <= 0
        ):
            raise ValueError("observation mismatch")
        trials.append(
            dict(
                **plan,
                correct=r["calls"] == 1 and exact(r["reply"], answers[i]),
                seconds=r["seconds"],
                requests=len(r["steps"]),
                tokens=sum(n for n, _ in r["steps"]) + r["output"],
            )
        )
    return dict(
        queries=QUERIES,
        answers=answers,
        trials=trials,
        totals=summarize(trials),
        models={
            m: summarize([t for t in trials if t["model"] == m])
            for m in sorted({t["model"] for t in trials})
        },
    )


def timing():
    packets = evidence()
    samples = repeat(
        lambda: [dump(answer(q, rows)) for q, rows in zip(QUERIES, packets, strict=True)],
        number=1000,
        repeat=11,
    )
    return dict(
        queries_per_batch=8,
        batches_per_repeat=1000,
        microseconds_per_batch=[round(s * 1000, 3) for s in samples],
    )


if __name__ == "__main__":
    result = (
        timing()
        if "--timing" in sys.argv
        else analyze(
            (Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "trials.jsonl").read_bytes()
        )
    )
    print(json.dumps(result, indent=2))
