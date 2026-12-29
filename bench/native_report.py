"""Replay the native CLI study. Recompute ordered pairs and quality losses without inference."""

import argparse
import hashlib
import json
import math
from pathlib import Path

from . import diagnostics, native, navigate
from .delivery import require
from .git_tool import REV
from .live import signature
from .native import digest
from .native_score import grade
from .stats import compare, matched, pairs, percentile, totals

DEFAULT = Path("results/native-cli")
NAVIGATION = Path("results/native-navigation")
DIAGNOSTICS = Path("results/native-diagnostics")
CONTRASTS = (
    ("raw", "labels"),
    ("tsv", "labels"),
    ("line", "labels"),
    ("line", "code"),
    ("labels", "code"),
)
NAV_CONTRASTS = (("index", "installed"), ("text", "installed"), ("literal", "installed"))
SCOPES = ("all", "24", "48")
LAYOUTS = {
    native: ("native-cli-v1", DEFAULT, CONTRASTS, SCOPES),
    navigate: ("native-navigation-v1", NAVIGATION, NAV_CONTRASTS, ("all",)),
    diagnostics: ("native-diagnostics-v1", DIAGNOSTICS, diagnostics.CONTRASTS, ("all", "18", "36")),
}
FIELDS = set(
    """task_id rep pos arm prompt_sha256 packet_sha256 elapsed_seconds cli_ms
    exit_code finished cli_turns tool_calls reply reply_sha256 trace""".split()
)
STEPS = set("evidence input output cached prefill_ms decode_ms".split())


def read_run(path, study=native):
    config = json.loads((path / "environment.json").read_text())
    protocol = dict(
        layout=LAYOUTS[study][0],
        arms=list(study.ARMS),
        seed=study.SEED,
        cases_sha256=signature(study.cases()),
        temperature=0,
        generation_seed=72,
        max_tokens=128,
        max_turns=3,
        cache=False,
    )
    if study is navigate:
        protocol["revision"] = REV
    if study is diagnostics:
        protocol.update(ruff=diagnostics.RUFF, wait=15)
    require(
        all(config.get(key) == value for key, value in protocol.items()), "study settings differ"
    )
    data = (path / "observations.jsonl").read_text().splitlines()
    steps = list(study.schedule())
    require(len(data) == len(steps), f"expected {len(steps)} attempts")
    rows = []
    for line, work in zip(data, steps, strict=True):
        obs = json.loads(line)
        require(
            set(obs) == FIELDS and all(set(s) == STEPS for s in obs["trace"]), "unexpected fields"
        )
        require(
            all(type(obs[k]) is int for k in ("pos", "rep", "exit_code", "cli_ms")),
            "invalid integer",
        )
        require(
            type(obs["elapsed_seconds"]) in (float, int) and math.isfinite(obs["elapsed_seconds"]),
            "invalid elapsed time",
        )
        rows.append(grade(obs, work))
    return config, rows


def comparisons(rows, scope, study=native):
    subset = [row for row in rows if scope == "all" or row["family"] == scope]
    out = {}
    for base, candidate in LAYOUTS[study][2]:
        records = pairs(subset, base, candidate)
        require(len(records) == len(subset) // len(study.ARMS), "missing paired observation")
        out[base + "-" + candidate] = compare(records)
    return out


def direct_summary(path):
    records = [json.loads(s) for s in (path / "direct.jsonl").read_text().splitlines()]
    times = []
    for q, item in zip(navigate.cases(), records, strict=True):
        value = item["elapsed_seconds"]
        require(
            set(item) == {"task_id", "sha256", "elapsed_seconds"}
            and item["task_id"] == q.key
            and item["sha256"] == digest(q.packet("installed") + "\n")
            and type(value) in (int, float)
            and math.isfinite(value)
            and value > 0,
            "invalid direct result",
        )
        times.append(value)
    return {
        "verified": len(times),
        "elapsed_seconds": round(sum(times), 6),
        **{f"p{q}": percentile(times, q / 100) for q in [50, 95, 99]},
    }


def report(path, rows, study=native):
    summary = {}
    for arm in study.ARMS:
        group = [r for r in rows if r["arm"] == arm]
        summary[arm] = totals(group)
        summary[arm]["delivered"] = sum(r["delivered"] for r in group)
        summary[arm]["client_ms"] = sum(r["cli_ms"] for r in group)
        summary[arm]["different_replies"] = sum(
            a["reply_sha256"] != b["reply_sha256"]
            for a, b in zip(
                sorted((r for r in group if r["rep"] == 0), key=lambda r: r["task_id"]),
                sorted((r for r in group if r["rep"] == 1), key=lambda r: r["task_id"]),
                strict=True,
            )
        )
    files = ["environment.json", "observations.jsonl"]
    if study is navigate:
        files.append("direct.jsonl")
    return {
        **({"direct": direct_summary(path)} if study is navigate else {}),
        "sha256": {name: hashlib.sha256((path / name).read_bytes()).hexdigest() for name in files},
        "summary": summary,
        "comparisons": {scope: comparisons(rows, scope, study) for scope in LAYOUTS[study][3]},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path)
    workload = parser.add_mutually_exclusive_group()
    workload.add_argument("--diagnostics", action="store_true", help="verify the Ruff study")
    workload.add_argument(
        "--navigation", action="store_true", help="verify the code-navigation study"
    )
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--write", action="store_true", help="write summary.json beside the source rows"
    )
    action.add_argument(
        "--check", action="store_true", help="require an exact match to summary.json"
    )
    parser.add_argument(
        "--export", type=Path, help="create a new directory of inputs for evaluate_efficiency.py"
    )
    args = parser.parse_args()
    study = diagnostics if args.diagnostics else navigate if args.navigation else native
    args.path = args.path or LAYOUTS[study][1]
    cfg, rows = read_run(args.path, study)
    content = report(args.path, rows, study)
    dest = args.path / "summary.json"
    if args.write:
        dest.write_text(json.dumps(content, allow_nan=False, indent=2) + "\n")
    if args.check:
        require(json.loads(dest.read_text()) == content, "summary differs from the observations")
    if args.export:
        args.export.mkdir(parents=True, exist_ok=False)
        for base, candidate in LAYOUTS[study][2]:
            data = matched(pairs(rows, base, candidate))
            (args.export / f"{base}-{candidate}.json").write_text(json.dumps(data, indent=2) + "\n")
    print(f"{cfg['client']}, {cfg['model']}, {len(rows)} attempts")
    for arm, s in content["summary"].items():
        print(
            f"{arm:7} {s['ok']}/{s['n']}  {s['delivered']} exact  {s['tokens']:,} tokens  {s['elapsed_seconds']:.2f} s  p95 {s['p95']:.3f} s"
        )
    for name, c in content["comparisons"]["all"].items():
        a = c["all"]
        print(
            name,
            c["verdict"],
            f"tokens saved {a['token_saving']}%  time saved {a['time_saving']}% {a['time_ci']}",
            " ".join(
                k + "=" + str(len(c[k])) for k in ("lost", "gained", "extra_turns", "new_unsafe")
            ),
        )


if __name__ == "__main__":
    main()
