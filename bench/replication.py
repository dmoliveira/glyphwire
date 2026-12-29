"""Prove a second checkpoint received the same tasks, first messages and tool data."""

import json
from pathlib import Path

from .audit import read_run

REPEATS = {"coder-logs": "logclient", "coder-lookup": "lookclient", "coder-git": "symbols"}
SETTINGS = (
    "layout",
    "seed",
    "n",
    "start",
    "families",
    "arms",
    "cycles",
    "constrained",
    "cache",
    "expected",
    "cases_sha256",
    "build",
    "ctx",
    "tiktoken",
    "temperature",
    "generation_seed",
    "max_tokens",
    "transport",
)
ROW = ("index", "task_id", "family", "arm", "rep", "pos")


def fingerprints(path):
    cfg, _, rows = read_run(path)
    records = []
    with (Path(path) / "transport.jsonl").open() as stream:
        for row, event in zip(rows, map(json.loads, stream), strict=True):
            if (event["task_id"], event["arm"]) != (row["task_id"], row["arm"]):
                raise ValueError("mismatched tool logs")
            first = row["trace"][0]
            records.append(
                tuple(row[k] for k in ROW)
                + (
                    first["prompt_sha256"],
                    first["constraint_bytes"],
                    event["bytes"],
                    event["sha256"],
                )
            )
    return cfg, records


def verify_match(first, second):
    a, one = fingerprints(first)
    b, two = fingerprints(second)
    if a["model"] == b["model"]:
        raise ValueError("expected different checkpoints")
    for key in SETTINGS:
        if a[key] != b[key]:
            raise ValueError(f"setting changed in {second}: {key}")
    if one != two:
        raise ValueError(f"trials, prompts or tool data differ in {second}")
    if (first / "packets.json").read_bytes() != (second / "packets.json").read_bytes():
        raise ValueError(f"tool outputs differ in {second}")
    return len(one)


def verify_repeats(root):
    total = sum(verify_match(root / first, root / other) for other, first in REPEATS.items())
    print(
        f"Verified {total} paired first prompts, transport digests and schedules across checkpoints."
    )


if __name__ == "__main__":
    verify_repeats(Path("results"))
