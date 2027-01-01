"""Generate the extended public tables directly from both verified summaries."""

from .cases import TASKS
from .protocol import VIEWS


def make(report, audit):
    s = report["totals"]
    before = report["first_attempts"]

    def cells(text):
        return "| " + " | ".join(str(v) for v in text) + " |"

    def fmt(value):
        return f"{value:,.2f}" if isinstance(value, float) else f"{value:,}"

    def passed(d):
        return f"{d['passed']}/{d['n']}"

    def delta(pair, k):
        return f"{pair['saved'][k]:.1f}%"

    lines = []
    add = lines.append
    add("# Study 20 · Measured costs and outcomes\n")
    add(
        "These tables price every main-trial request and its local check. Each job means one bug, model, order and policy. Percentage savings compare short-first with full-first. A negative figure means the shorter view cost more. The final grade requires the last attempt to pass every host and held-out check.\n"
    )
    add("## Where the tokens went\n")
    add("| Cost | Full first | Short first | Difference in favor of short first |")
    add("|---|---:|---:|---:|")
    for label, fn in [
        ("Initial input", lambda r, b: b["input"]),
        ("Initial output", lambda r, b: b["output"]),
        ("Retry input", lambda r, b: r["input"] - b["input"]),
        ("Retry output", lambda r, b: r["output"] - b["output"]),
        ("Total tokens", lambda r, b: r["tokens"]),
        ("Cached input", lambda r, b: r["cached"]),
        ("Uncached input", lambda r, b: r["uncached"]),
        ("Requests", lambda r, b: r["turns"]),
        ("Generation, s", lambda r, b: r["generation"]),
        ("Host checks, s", lambda r, b: r["gate"]),
        ("Total time, s", lambda r, b: r["elapsed"]),
    ]:
        a, b = [fn(s[k], before[k]) for k in VIEWS]
        add(cells([label, fmt(a), fmt(b), fmt(a - b)]))
    add("\n## Attempts and recoveries\n")
    add(
        "| Policy | Passed on first try | Retries | Recovered | Both failed live | Accepted then failed hidden | Final passes |"
    )
    add("|---|---:|---:|---:|---:|---:|---:|")
    for k in VIEWS:
        v = s[k]
        add(
            cells(
                [
                    k.title() + " first",
                    passed(before[k]),
                    v["retries"],
                    v["rescued"],
                    v["exhausted"],
                    v["escapes"],
                    passed(v),
                ]
            )
        )
    add(
        "\nThe next comparison keeps the first attempt of each measured job as a diagnostic. The rows reuse responses. Each loss is a previously passing repair that failed with the shorter view. Each extra turn counts a matched pair that needed more requests for equal or better accuracy.\n"
    )
    add(
        "| Comparison | Full passed | Short passed | Token savings | Time savings | Losses | Gains | Extra turns |"
    )
    add("|---|---:|---:|---:|---:|---:|---:|---:|")
    for title, z in [
        ("First attempt only", before),
        ("Short first with retry vs full once", report["short_vs_single_full"]),
        ("Both allow one retry", s),
        ("Passed both ways", report["shared"]),
    ]:
        add(
            cells(
                [
                    title,
                    passed(z["full"]),
                    passed(z["short"]),
                    delta(z, "tokens"),
                    delta(z, "elapsed"),
                    len(z["losses"]),
                    len(z["gains"]),
                    len(z["extra_turns"]),
                ]
            )
        )
    add("\n## By model and block\n")
    add(
        "| Run | Full passed | Short passed | Full tokens | Short tokens | Token savings | Uncached input savings | Time savings |"
    )
    add("|---|---:|---:|---:|---:|---:|---:|---:|")
    for name, z in [
        *report["groups"].items(),
        *report["models"].items(),
        *[(f"Block {b}", t) for b, t in report["blocks"].items()],
        ("Overall", s),
    ]:
        add(
            cells(
                [
                    name,
                    passed(z["full"]),
                    passed(z["short"]),
                    fmt(z["full"]["tokens"]),
                    fmt(z["short"]["tokens"]),
                    *[delta(z, k) for k in ("tokens", "uncached", "elapsed")],
                ]
            )
        )
    add("\n## Timing distribution\n")
    add("| Clock, s | Policy | p50 | p95 | p99 |")
    add("|---|---|---:|---:|---:|")
    for lab, k in [("Generation", "generation"), ("Host check", "gate"), ("Total", "elapsed")]:
        for v in VIEWS:
            add(
                cells(
                    [
                        lab,
                        v.title() + " first",
                        *[fmt(s[v][k + "_quantiles"][str(n)]) for n in (50, 95, 99)],
                    ]
                )
            )
    add(
        "\nTimes are measured per job, including any second call. Percentiles use nearest ranks. At 48 jobs per policy, p99 is the observed maximum. The total excludes setup, log writes between attempts and separate grading. It includes fresh thread and local interpreter startup.\n"
    )
    add("## Workload sensitivity\n")
    add("| Subset | Pairs | Fewer tokens | Faster | Token savings | Time savings |")
    add("|---|---:|---:|---:|---:|---:|")
    for name, z in [
        ("All", s),
        ("Both pass", report["shared"]),
        ("Changed prompt", report["changed"]["True"]),
        ("Identical input", report["changed"]["False"]),
    ]:
        add(
            cells(
                [
                    name,
                    z["full"]["n"],
                    z["token_wins"],
                    z["time_wins"],
                    delta(z, "tokens"),
                    delta(z, "elapsed"),
                ]
            )
        )
    add(
        "\n95% percentile intervals for savings use 100,000 paired bootstrap draws, seed 2020. Resample issues, preserving all model and block observations of a sampled issue. The same-success subset includes only pairs where both final repairs passed.\n"
    )
    add("| Subset | Total tokens | Generation time | Time including checks |")
    add("|---|---:|---:|---:|")
    for name, d in (("All", "intervals"), ("Both pass", "shared_intervals")):
        add(
            cells(
                [
                    name,
                    *[
                        " to ".join(f"{v:.1f}%" for v in report[d][k])
                        for k in ("tokens", "generation", "elapsed")
                    ],
                ]
            )
        )
    add("\n| Project excluded | Token savings | Generation savings | Total time savings |")
    add("|---|---:|---:|---:|")
    for project, row in report["leave_out"].items():
        add(cells([project, *[f"{row[k]:.1f}%" for k in ("tokens", "generation", "elapsed")]]))
    add("\n## Per issue\n")
    add(
        "| Function | Full passed | Short passed | Full retries | Short retries | Token savings | Time savings |"
    )
    add("|---|---:|---:|---:|---:|---:|---:|")
    for k, t in TASKS.items():
        z = report["issues"][k]
        add(
            cells(
                [
                    t["symbol"],
                    passed(z["full"]),
                    passed(z["short"]),
                    z["full"]["retries"],
                    z["short"]["retries"],
                    delta(z, "tokens"),
                    delta(z, "elapsed"),
                ]
            )
        )
    add("\n## Every failed first attempt\n")
    add("| Job | Issue | Model | First view | Trigger | Passed after retry |")
    add("|---|---|---|---|---|---|")
    for retry in audit["retried"]:
        add(
            cells(
                [retry[k] for k in ("job", "task", "model", "first", "reason")]
                + ["yes" if retry["recovered"] else "no"]
            )
        )
    add("\n## Follow-up on earlier failures\n")
    add(
        "The two feedback formats ran later. The first row repeats the matching original retry only. The table excludes the common initial attempt. We charge the format instructions and the previous patch within each message.\n"
    )
    add("| Message | Requests | Input | Output | Tokens | Passed |")
    add("|---|---:|---:|---:|---:|---:|")
    for name, k in [("Original retry", "original"), ("English", "plain"), ("Compact rows", "rows")]:
        v = audit["feedback"]["totals"][k]
        add(
            cells(
                [name, v["turns"], fmt(v["input"]), fmt(v["output"]), fmt(v["tokens"]), passed(v)]
            )
        )
    add(
        "\nSee the [full analysis](summary.json), [follow-up audit](audit.json), [protocol](PROTOCOL.md) and [case sources](CASES.md)."
    )
    return "\n".join(lines) + "\n"
