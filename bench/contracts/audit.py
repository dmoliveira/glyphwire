"""Additional descriptive checks for filter parity, payload size, and timing sensitivity."""

import json
from collections import Counter
from pathlib import Path
from statistics import median

from glyphwire._json import dump, load

from ..stats import pairs, saving
from .hint import attach
from .report import OUT, read_archive
from .study import ARMS, MODELS
from .workspace import Project


def overhead(rows, count):
    packets = {}
    for task in sorted({r["task"] for r in rows}):
        a, b = [Project(task, k) for k in ARMS]
        plain = a.call("run_tests", {})
        auto = b.call("run_tests", {})
        packets[task] = dict(path=count(plain), auto=count(auto), extra=count(auto) - count(plain))
    checked = 0
    for row in rows:
        # Reuse each observed action sequence on both arms, never call a model.
        a, b = [Project(row["task"], k) for k in ARMS]
        for action in row["actions"][:12]:
            name, args = action["tool"], action["args"]
            plain, auto = [w.call(name, args) for w in (a, b)]
            if name == "run_tests":
                if dump(attach(load(plain), a.files)) != auto:
                    raise ValueError("adapter output changed")
                checked += 1
            if (name != "run_tests" or a.task.local) and plain != auto:
                raise ValueError("unexpected difference")
    return dict(initial=packets, checked_test_responses=checked)


def describe(rows):
    result = {}
    for label in ("external", "local", "combined"):
        subset = [r for r in rows if label == "combined" or r["local"] == (label == "local")]
        matches = [
            pair for m in MODELS for pair in pairs([r for r in subset if r["model"] == m], *ARMS)
        ]
        saved = {}
        for task in sorted({r["task"] for r in subset}):
            values = [
                sum(r["seconds"] for r in subset if r["arm"] == arm and r["task"] != task)
                for arm in ARMS
            ]
            saved[task] = saving(*values)
        result[label] = dict(
            actions={
                a: dict(
                    sorted(
                        Counter(
                            action["tool"]
                            for r in subset
                            if r["arm"] == a
                            for action in r["actions"]
                        ).items()
                    )
                )
                for a in ARMS
            },
            seconds_saved_median=round(median(a["seconds"] - b["seconds"] for a, b in matches), 6),
            faster=sum(b["seconds"] < a["seconds"] for a, b in matches),
            fewer_tokens=sum(
                b["prompt_tokens"] + b["output"] < a["prompt_tokens"] + a["output"]
                for a, b in matches
            ),
            leave_one_issue_out_time_savings=saved,
        )
    return result


if __name__ == "__main__":
    import tiktoken

    enc = tiktoken.get_encoding("o200k_base")
    _, rows = read_archive(Path(OUT / "trials.jsonl"))
    print(
        json.dumps(
            dict(
                overhead=overhead(rows, lambda s: len(enc.encode_ordinary(s))),
                sensitivity=describe(rows),
            ),
            indent=2,
        )
    )
