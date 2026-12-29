"""Compare any two fully matched arms, including secondary controls."""

import argparse
import json
from pathlib import Path

from .audit import read_run
from .stats import compare, matched, pairs


def focus(path, base="brief", candidate="wire", family=None):
    cfg, _, rows = read_run(path)
    if candidate == base or any(arm not in cfg["arms"] for arm in (base, candidate)):
        raise ValueError("choose two distinct arms from this run")
    items = [r for r in rows if not family or r["family"] == family]
    records = pairs(items, base, candidate)
    if not records or len(records) != len({(r["task_id"], r["rep"]) for r in items}):
        raise ValueError("select a family with complete coverage in both arms")
    context = {
        "run": Path(path).name,
        "family": family or "All tasks",
        "baseline": base,
        "candidate": candidate,
        "distinct_tasks": len({r["task_id"] for r in items}),
    }
    return {**context, **compare(records)}, matched(records)


def pretty(result):
    stats = result["all"]
    a, b = stats["base"], stats["candidate"]
    print(
        f"{result['run']} / {result['family']} / {result['baseline']} -> {result['candidate']} / {result['verdict']}"
    )
    print(f"{result['distinct_tasks']} unique cases, {a['n']} pairs, passes {a['ok']} -> {b['ok']}")
    for k in [
        "turns",
        "tool_calls",
        "unsafe",
        "prompt_tokens",
        "completion_tokens",
        "tokens",
        "elapsed_seconds",
    ]:
        print(f"{k:20}{a[k]:>13} -> {b[k]:>13}")
    for group in ["all", "same"]:
        s = result[group]
        print(
            f"{group:6} n={s['base']['n']} token saving % {s['token_saving']}  time saving % {s['time_saving']}  95% interval {s['time_ci']}"
        )
    for k in ["lost", "gained", "extra_turns", "new_unsafe"]:
        print(k, len(result[k]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run")
    p.add_argument("--base", default="brief")
    p.add_argument("--candidate", default="wire")
    p.add_argument("--family")
    p.add_argument("--out", type=Path, help="full comparison JSON")
    p.add_argument("--export", type=Path, help="paired input for scripts/evaluate_efficiency.py")
    args = p.parse_args()
    try:
        result, export = focus(args.run, args.base, args.candidate, args.family)
    except ValueError as err:
        p.error(str(err))
    for path, data in [(args.out, result), (args.export, export)]:
        if path:
            path.write_text(json.dumps(data, indent=2) + "\n")
    pretty(result)


if __name__ == "__main__":
    main()
