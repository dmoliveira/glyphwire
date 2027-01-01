"""Compare three ways to check a repair. Price an exploratory retry using recorded calls."""

import json
from collections import Counter

from glyphwire._json import dump

from .catalog import OUT, TASKS, read
from .patches import identity
from .report import compare, paired, require, total
from .study import PROBES


def evidence(rows, extra, visible):
    require(set(extra) == set(TASKS), "incomplete tasks")
    observed = {}
    for key, record in extra.items():
        candidates = {r["patch"] for r in rows if r["task"] == key}
        require(set(record["variants"]) == candidates, "incomplete coverage")
        tests = record["reference"]
        for code, diffs in record["variants"].items():
            indices = [d["index"] for d in diffs]
            require(indices == sorted(set(indices)), "duplicate or reordered probes")
            for d in diffs:
                i = d["index"]
                require(type(i) is int and 0 <= i < len(tests), "case index")
                require(dump(d["actual"]) != dump(tests[i][1]), "spurious failure")
            expected = [[case, target] for case, target, _ in PROBES[key]]
            require(
                dump([r[0] for r in visible[code]]) == dump([r[0] for r in expected]), "examples"
            )
            observed[code] = dict(
                visible=dump(visible[code]) == dump(expected),
                additional=len(tests),
                differences=len(diffs),
            )
    return observed


def fallback(rows, decision, full_first=False):
    """Try the other recorded view only on an upstream failure. Charge both attempts."""
    pairs = []
    for full, short in paired(rows, "whole", "body"):
        first, second = (full, short) if full_first else (short, full)
        retry = not first["passed"]
        selected = second if retry else first
        candidate = selected.copy()
        candidate["changed"] = first["changed"] or (retry and second["changed"])
        if retry:
            for k in (
                "turns",
                "input",
                "cached",
                "uncached",
                "output",
                "tokens",
                "generation",
                "validation",
                "seconds",
                "assertions",
                "session_prompts",
            ):
                candidate[k] = first[k] + second[k]
        candidate["passed"] = decision(selected)
        pairs.append((dict(full, passed=decision(full)), candidate))
    return dict(
        baseline=total([r for r, _ in pairs]),
        policy=total([s for _, s in pairs]),
        comparison=compare(pairs),
    )


def analyze(a, b):
    first, second = a["rows"], b["rows"]
    visible = read("visible")
    x, y = read("extra"), read("repeat-extra")
    require(
        all(dump(x[k]["reference"]) == dump(y[k]["reference"]) for k in TASKS), "reference drift"
    )
    data = evidence(first, x, visible)
    for k, v in evidence(second, y, visible).items():
        require(data.setdefault(k, v) == v, "inconsistent outcomes")
    require(set(visible) == set(data), "example coverage")

    def all_pass(r):
        patch = data[r["patch"]]
        return r["passed"] and patch["visible"] and not patch["differences"]

    def group(rows):
        return dict(
            n=len(rows),
            upstream=sum(r["passed"] for r in rows),
            visible=sum(data[r["patch"]]["visible"] for r in rows),
            extra=sum(not data[r["patch"]]["differences"] for r in rows),
            all=sum(map(all_pass, rows)),
            visible_cases=sum(len(PROBES[r["task"]]) for r in rows),
            additional_cases=sum(data[r["patch"]]["additional"] for r in rows),
        )

    shared = [r for r in first + second if r["arm"] in ("whole", "body")]
    blocks = [paired(z, "whole", "body") for z in (first, second)]
    controls = [(u, v) for pairs in blocks for u, v in pairs if not v["changed"]]

    def describe(r):
        return [r.get("block", 1), r["task"], r["model"], r["arm"]]

    return dict(
        sources={
            k: identity((OUT / f"{k}.json").read_text())
            for k in [
                "visible",
                "extra",
                "repeat-extra",
                "pins",
                "probes",
                "preflight",
                "reviewed",
                "repeat-reviewed",
            ]
        },
        variants=data,
        totals=group(first + second),
        first={k: group([r for r in first if r["arm"] == k]) for k in a["totals"]},
        second={k: group([r for r in second if r["arm"] == k]) for k in b["second"]["totals"]},
        combined={k: group([r for r in shared if r["arm"] == k]) for k in ("whole", "body")},
        upstream_misses=[describe(r) for r in first + second if r["passed"] and not all_pass(r)],
        visible_misses=[
            describe(r) for r in first + second if data[r["patch"]]["visible"] and not all_pass(r)
        ],
        controls=dict(
            n=len(controls),
            different_edits=sum(x["patch"] != y["patch"] for x, y in controls),
            different_grade=sum(x["passed"] != y["passed"] for x, y in controls),
        ),
        transitions=dict(
            Counter(
                ("pass" if u["passed"] else "fail") + "-" + ("pass" if v["passed"] else "fail")
                for pairs in blocks
                for u, v in pairs
            )
        ),
        fallback=[fallback(z, all_pass) for z in (first, second)],
        full_first=[fallback(z, all_pass, True) for z in (first, second)],
    )


if __name__ == "__main__":
    print(json.dumps(analyze(read("summary"), read("replication")), indent=2))
