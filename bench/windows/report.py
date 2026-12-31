"""Rebuild all expected replies from pinned history, check digests and summarize."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path

import tiktoken

from bench import stats
from glyphwire._json import dump, load

from .codec import WIDTH, candidates, decode
from .server import TOOL
from .study import ARMS, KINDS, NAME, OUT, collect, digest, reads, schedule

SOURCE = "0ffe85ca5418d4f025ebb284972901f9ee437422fde13bd6d6182ecffc5c78b0"
ARCHIVE = "48b88e107358241d3ebe3177463df0f7775a84cee969e4b24eb2087f203a62c8"
ENCODINGS = ("o200k_base", "cl100k_base")


def sizes(key, rows, encoders):
    opts = candidates(key, rows)
    for text in opts.values():
        if decode(text, key) != rows:
            raise ValueError("codec mismatch")
    one = [dump([key, i, names]) for i, names in enumerate(rows)]
    options = {k: [v] for k, v in opts.items()} | {"one": one, "last": [one[-1]]}
    counts = {}
    for enc in encoders:

        def count(text, tokenizer=enc):
            return len(tokenizer.encode_ordinary(text))

        counts[enc.name] = {name: sum(map(count, replies)) for name, replies in options.items()}
    picks = {
        "one": "one",
        "plain": "plain",
        "tokens": min(opts, key=counts[ENCODINGS[0]].get),
        "bytes": min(opts, key=lambda k: len(opts[k].encode())),
    }
    values = {}
    for arm, choice in picks.items():
        requests = [dump(dict(name=TOOL, arguments=dict(key=key, read=m))) for m in reads(arm)]
        values[arm] = dict(
            sha256=digest(options[choice]),
            choice=choice,
            request=[sum(len(enc.encode_ordinary(r)) for r in requests) for enc in encoders],
            response=[counts[enc.name][choice] for enc in encoders],
        )
    return values, counts


def compute(directory):
    source = collect()
    if digest(source) != SOURCE:
        raise ValueError("different Git data")
    raw = (directory / NAME).read_bytes()
    if directory.resolve() == OUT.resolve() and sha256(raw).hexdigest() != ARCHIVE:
        raise ValueError("unexpected timing archive")
    encoders = [tiktoken.get_encoding(name) for name in ENCODINGS]
    control = {kind: {name: Counter() for name in ENCODINGS} for kind in KINDS}
    answers = []
    for key, rows in enumerate(source):
        values, counts = sizes(key, rows, encoders)
        answers.append(values)
        for name in ENCODINGS:
            control[KINDS[key % len(KINDS)]][name].update(counts[name])
    by_kind = {kind: [] for kind in KINDS}
    for line, trial in zip(raw.splitlines(), schedule(), strict=True):
        data = load(line.decode())
        key = trial["key"]
        expected = answers[key][trial["arm"]]
        ns = data["ns"]
        if type(ns) is not int or ns <= 0 or data != trial | dict(ns=ns, sha256=expected["sha256"]):
            raise ValueError("incorrect order, time or reply")
        by_kind[KINDS[key % len(KINDS)]].append(
            trial | expected | dict(task_id=key // len(KINDS), elapsed_seconds=ns / 1e9)
        )
    return {
        kind: dict(controls=control[kind], arms=summarize(records))
        for kind, records in by_kind.items()
    }


def summarize(records):
    result = {}
    for arm in ARMS:
        rows = [r for r in records if r["arm"] == arm]
        times = [1000 * r["elapsed_seconds"] for r in rows]
        first = [r for r in rows if not r["rep"]]
        entry = dict(
            calls=len(rows) * len(reads(arm)),
            lists=len(rows) * WIDTH,
            formats=Counter(r["choice"] for r in first),
            ms=round(sum(times), 3),
            percentiles_ms=[round(stats.percentile(times, q), 3) for q in (0.5, 0.95, 0.99)],
        )
        for part in ("request", "response"):
            entry[part] = [sum(r[part][i] for r in first) for i in range(len(ENCODINGS))]
        entry["payload"] = [a + b for a, b in zip(entry["request"], entry["response"], strict=True)]
        result[arm] = entry
    base = result["plain"]
    for arm in ("one", "tokens", "bytes"):
        item = result[arm]
        pairs = stats.pairs(records, "plain", arm)
        item["token_savings"] = [
            stats.saving(a, b) for a, b in zip(base["payload"], item["payload"], strict=True)
        ]
        item["time_saving"] = stats.saving(base["ms"], item["ms"])
        item["ci"] = stats.interval(pairs)
        item["faster"] = sum(a["elapsed_seconds"] > b["elapsed_seconds"] for a, b in pairs)
        item["qualified"] = min(item["token_savings"]) >= 20 and item["ci"][0] > 10
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", nargs="?", type=Path, default=OUT)
    args = parser.parse_args()
    import json

    print(json.dumps(compute(args.directory), indent=2))
