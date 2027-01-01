"""Rebuild the study without calling a model or executing a recorded patch."""

import json
from itertools import combinations, groupby, product
from math import isfinite

from glyphwire._json import dump
from scripts.evaluate_efficiency import compare_results

from ..checked_edits.trial import records, require
from ..stats import percentile
from ..upstream.patches import identity
from .cases import CASES, OUT, PROJECTS, fixture, read
from .study import ARMS, MODELS, score, walk


def aggregate(group):
    row, g = group[-1]
    attempts = [r for r, _ in group]
    sessions = [r["steps"] for r in attempts]
    tokens = sum(n for steps in sessions for n, _ in steps)
    cache = sum(c for steps in sessions for _, c in steps)
    out = sum(x["output"] for x in attempts)
    elapsed = sum(r["elapsed"] for r in attempts)
    gen = sum(r["generation"] for r in attempts)
    accepted = row["error"] is None
    passed = accepted and g["error"] is None
    return dict(
        job=row["job"],
        key=row["key"],
        project=CASES[row["key"]][0],
        arm=row["arm"],
        model=row["model"],
        task_id=row["key"] + "/" + row["model"],
        turns=sum(map(len, sessions)),
        tool_calls=sum(r["calls"] for r in attempts),
        prompt_tokens=tokens,
        cached_prompt_tokens=cache,
        uncached=tokens - cache,
        completion_tokens=out,
        tokens=tokens + out,
        first_input=sum(x[0][0] for x in sessions),
        after_read=sum(n for x in sessions for n, c in x[1:]),
        elapsed_seconds=elapsed,
        generation=gen,
        gate=elapsed - gen,
        session_prompts=sessions,
        passed=passed,
        escapes=accepted and not passed,
        retries=len(group) - 1,
        exact=row["patch"] == identity(fixture(row["key"])[0]),
        error=row["error"] or g["error"],
    )


COSTS = (
    "prompt_tokens",
    "cached_prompt_tokens",
    "uncached",
    "completion_tokens",
    "tokens",
    "first_input",
    "after_read",
    "turns",
    "tool_calls",
    "elapsed_seconds",
    "generation",
    "gate",
    "passed",
    "retries",
    "exact",
    "escapes",
)


def total(rows):
    return dict(
        n=len(rows),
        **{k: sum(r[k] for r in rows) for k in COSTS},
        **{
            "p" + str(q): percentile([r["elapsed_seconds"] for r in rows], q / 100)
            for q in (50, 95, 99)
        },
    )


def savings(a, b):
    return {k: 100 * (1 - b[k] / a[k]) for k in ("tokens", "uncached", "elapsed_seconds")}


def compare(rows, a, b):
    left, right = [{r["task_id"]: r for r in rows if r["arm"] == arm} for arm in (a, b)]
    require(left.keys() == right.keys() and len(left) == 16, "pairs")
    pairs = [(r, right[k]) for k, r in left.items()]

    def which(fn):
        return [y["job"] for x, y in pairs if fn(x, y)]

    def sample(projects):
        return savings(
            *(
                total([r for p in projects for r in group.values() if r["project"] == p])
                for group in (left, right)
            )
        )

    draws = [sample(ps) for ps in product(PROJECTS, repeat=4)]
    ci = {k: [percentile([s[k] for s in draws], q) for q in (0.025, 0.975)] for k in draws[0]}
    models = {
        m: savings(
            *(total([r for r in group.values() if r["model"] == m]) for group in (left, right))
        )
        for m in MODELS
    }
    lost = which(lambda x, y: x["passed"] and not y["passed"])
    extra = which(lambda x, y: y["turns"] > x["turns"] and y["passed"] >= x["passed"])
    escapes = which(lambda x, y: y["escapes"])
    reliable = not (lost or extra or escapes) and all(
        min(v["tokens"], v["uncached"]) > 0 for v in models.values()
    )

    def metrics(data):
        keys = (
            "task_id",
            "passed",
            "turns",
            "tool_calls",
            "prompt_tokens",
            "cached_prompt_tokens",
            "completion_tokens",
            "session_prompts",
            "elapsed_seconds",
        )
        return [{k: r[k] for k in keys} for r in data.values()]

    return dict(
        saved=sample(PROJECTS),
        ci=ci,
        models=models,
        omit={key: sample([k for k in PROJECTS if k != key]) for key in PROJECTS},
        lost=lost,
        extra=extra,
        escapes=escapes,
        gained=which(lambda x, y: y["passed"] and not x["passed"]),
        faster=len(which(lambda x, y: y["elapsed_seconds"] < x["elapsed_seconds"])),
        smaller=len(which(lambda x, y: y["tokens"] < x["tokens"])),
        expand=reliable,
        speed=reliable
        and ci["elapsed_seconds"][0] > 0
        and all(v["elapsed_seconds"] > 0 for v in models.values()),
        efficiency=compare_results(
            dict(baseline=metrics(left), candidate=metrics(right)), compact=True
        ),
    )


def analyze(root=OUT):
    for ref in read("reference").values():
        require(
            len(ref["good"]) == len(ref["broken"]) == 10 and len(set(ref["q"])) == 10, "test count"
        )
        changed = [
            i for i, (x, y) in enumerate(zip(ref["good"], ref["broken"], strict=True)) if x != y
        ]
        require(changed[:2] == [0, 1] and changed[-1] >= 4, "bad regression")
    paths = [root / (name + ".jsonl") for name in ("live", "grades")]
    attempts = []
    for r, g in zip(walk(records(paths[0])), records(paths[1]), strict=True):
        require(
            g["record"] == identity(dump(r))
            and score(r, r["reply"], r["calls"], True, recorded=g["observed"])
            == {k: v for k, v in g.items() if k != "record"},
            "grade mismatch",
        )
        require(
            all(isfinite(r[k]) and r[k] > 0 for k in ("seconds", "generation", "elapsed"))
            and r["elapsed"] >= r["generation"] >= r["seconds"]
            and type(r["output"]) is int
            and r["output"] > 0,
            "timing or output",
        )
        attempts.append((r, g))
    rows = [aggregate(list(group)) for _, group in groupby(attempts, key=lambda x: x[0]["job"])]
    return dict(
        digests={
            p.name: identity(p.read_text())
            for p in paths + [OUT / "pins.json", OUT / "reference.json"]
        },
        rows=rows,
        totals={k: total([r for r in rows if r["arm"] == k]) for k in ARMS},
        models={
            m: {k: total([r for r in rows if r["arm"] == k and r["model"] == m]) for k in ARMS}
            for m in MODELS
        },
        comparisons={a + "_" + b: compare(rows, a, b) for a, b in combinations(ARMS, 2)},
    )


def write(check=False):
    data = analyze()
    path = OUT / "summary.json"
    raw = json.dumps(data, indent=2, allow_nan=False) + "\n"
    if check:
        require(path.read_text() == raw, "changed summary")
    else:
        path.write_text(raw)
    print("Verified", len(data["rows"]), "jobs")


if __name__ == "__main__":
    import sys

    write("--check" in sys.argv)
