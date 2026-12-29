"""Generate the quick read and a tidy CSV from the study summaries and client checks."""

import argparse
import csv
import io
import json
from html import escape
from pathlib import Path

from glyphwire._version import VERSION

from .delivery_report import projected
from .press import LOGO

ROOT = Path("results")
SITE = Path("docs/summary")
SOURCE = Path(__file__).with_name("summary_site")
CLIENTS = {
    "codex": "Codex CLI",
    "claude": "Claude Code · bare",
    "dsh": "DeepSeek Harness",
    "gemini": "Gemini CLI",
    "opencode": "OpenCode",
    "copilot": "Copilot CLI",
    "copilot-only": "Copilot · demo only",
}
STUDIES = [
    ("workflow", "brief", "CI tool chosen by the model"),
    ("logclient", "brief", "Codex MCP · log reading"),
    ("lookclient", "brief", "Codex MCP · typed lookup"),
    ("selection", "english", "English → two-letter menu"),
    ("records", "brief", "Repeated JSON keys"),
    ("holdout", "brief", "Mixed coding tasks"),
    ("coder-lookup", "brief", "Smaller model · lookup"),
    ("coder-git", "brief", "Smaller model · Git index"),
]
NATIVE = [
    ("native-cli", "raw-labels", "Fix · original log"),
    ("native-cli", "tsv-labels", "Fix · TSV log"),
    ("native-cli", "labels-code", "Reply · operator to letters"),
    ("native-navigation", "index-installed", "Search · full JSON index"),
    ("native-navigation", "text-installed", "Search · full text index"),
    ("native-navigation", "literal-installed", "Search · exact text"),
    ("native-diagnostics", "raw-fields", "Lint · original JSON"),
    ("native-diagnostics", "minified-fields", "Lint · minified JSON"),
    ("native-diagnostics", "json-fields", "Lint · column table"),
    ("native-diagnostics", "concise-fields", "Lint · Ruff concise"),
]
DATA_FIELDS = (
    "n",
    "ok",
    "invalid",
    "unsafe",
    "turns",
    "tool_calls",
    "prompt_tokens",
    "cached_prompt_tokens",
    "completion_tokens",
    "tokens",
    "prefill_ms",
    "decode_ms",
    "elapsed_seconds",
    "p50",
    "p95",
    "p99",
)
FLAGS = ("lost", "gained", "extra_turns", "new_unsafe")


def read(study):
    return json.loads((ROOT / study / "summary.json").read_text())


def comparisons():
    # Include every archived contrast, including descriptive splits and negative results.
    for f in sorted(ROOT.glob("*/config.json")):
        study = f.parent.name
        for group, stats in read(study).items():
            for baseline, comp in stats["comparisons"].items():
                yield study, group, baseline, comp
    for study in ("native-cli", "native-navigation", "native-diagnostics"):
        for group, summary in read(study)["comparisons"].items():
            for pair, comp in summary.items():
                yield study, group, pair, comp


def vocabulary():
    table_rows = []
    for folder, methods in (
        (
            "selection",
            (
                ("english", "English action"),
                ("json", "JSON action"),
                ("brief", "Terse command"),
                ("bare", "Item ID only"),
                ("wire", "Two letters"),
            ),
        ),
        (
            "instructions",
            (
                ("brief", "Terse command"),
                ("bare", "Item ID only"),
                ("wire", "Two letters"),
                ("skill", "Two letters + skill"),
            ),
        ),
    ):
        result = read(folder)["All tasks"]["summary"]
        for key, label in methods:
            row = result[key]
            table_rows.append(
                [
                    "On" if folder == "selection" else "Off",
                    label,
                    f"{row['ok']}/{row['n']}",
                    str(row["invalid"]),
                    str(row["turns"]),
                    f"{row['tokens']:,}",
                    f"{row['elapsed_seconds']:.2f} s",
                ]
            )
    return table_rows


VOCAB_TITLE = ["Grammar", "Reply format", "Correct", "Retries", "Turns", "Tokens", "Elapsed"]
VOCAB_INTRO = (
    "The host offered a menu of files or help topics. With an output grammar, the model could emit only an allowed response. "
    "Without one, the host allowed a single retry. The second trial reused the questions with different menus. Compare rows within each trial."
)
VOCAB_NOTE = (
    "With the grammar on, the single ID used 24 fewer tokens overall than the two-letter command and missed two questions. "
    "With the grammar off, prepending the skill saved retries but used 28.0% more tokens than the two-letter menu alone. "
    "It gained 38 answers and lost eight. A host still needs to check every proposal."
)


def primaries():
    """Reuse the primary contrast in the original viewer, including both edit subsets."""
    catalog = json.loads(SOURCE.with_name("site").joinpath("studies.json").read_text())
    entries = {}
    for folder, entry in catalog.items():
        key = (folder, entry.get("group", "All tasks"), "brief")
        entries[key] = (entry["name"], f"../../results/{folder}/report.md")
    entries.update(
        {
            ("native-cli", "all", "raw-labels"): ("Repair", "../native-results.md"),
            ("native-navigation", "all", "index-installed"): ("Code search", "../navigation.md"),
            ("native-diagnostics", "all", "raw-fields"): ("Ruff diagnostics", "../diagnostics.md"),
        }
    )
    return entries


def by_order(comp):
    return comp["efficiency"]["comparison"]["by_order"]


def orders(data):
    """Keep sums for the two orders separate and avoid pooling incompatible clock boundaries."""
    selected = [
        ("CI · model chose tool", ("workflow", "All tasks", "brief")),
        ("Codex MCP · logs", ("logclient", "All tasks", "brief")),
        ("Codex MCP · lookup", ("lookclient", "All tasks", "brief")),
        ("Claude Code · repair", ("native-cli", "all", "raw-labels")),
        ("Claude Code · search", ("native-navigation", "all", "index-installed")),
        ("Claude Code · lint", ("native-diagnostics", "all", "raw-fields")),
    ]
    for title, key in selected:
        c = data[key]
        d = by_order(c)
        a, b = (d[k]["elapsed_seconds"] for k in ("baseline-first", "candidate-first"))
        yield f"| {title} | {d['pairs']} | {a:+.2f} s | {b:+.2f} s | {a + b:+.2f} s |".replace(
            "-", "−"
        )


def screening(data):
    """Within-study direction only, with each primary comparison counted once."""
    comparisons = [data[key] for key in primaries()]
    cheaper = [c for c in comparisons if c["all"]["token_saving"] > 0]
    faster = [c for c in comparisons if c["all"]["time_saving"] > 0]
    both = [c for c in cheaper if c["all"]["time_saving"] > 0]
    flags = ("lost", "new_unsafe", "extra_turns")
    lost = [c for c in comparisons if c["lost"]]
    return {
        "FEWER_TOKENS": len(cheaper),
        "LESS_TIME": len(faster),
        "BOTH": len(both),
        "BOTH_FLAGGED": sum(any(c[k] for k in flags) for c in both),
        "EVER_LOST": len(lost),
        "MASKED": sum(len(c["gained"]) >= len(c["lost"]) for c in lost),
        "MORE_TURNS": sum(bool(c["extra_turns"]) for c in comparisons),
        "NEW_RISK": sum(bool(c["new_unsafe"]) for c in comparisons),
    }


def markdown(data, counts):
    main = primaries()
    verdicts = [data[key]["verdict"] for key in main]
    output = [
        "# Glyphwire · All primary comparisons",
        "",
        "[Three-page summary](https://dmoliveira.github.io/glyphwire/summary/) · [PDF](glyphwire-summary.pdf) · [Excel](glyphwire-results.xlsx) · [CSV](benchmarks.csv) · [Original experiments](https://dmoliveira.github.io/glyphwire/) · [Native CLI trials](https://dmoliveira.github.io/glyphwire/native/) · [Install](https://dmoliveira.github.io/glyphwire/install/)",
        "",
        f"**{counts['STUDIES']} studies** · {counts['ATTEMPTS']} attempts · {counts['TURNS']} model turns · {counts['TOKENS']} total tokens. Each attempt counts once in this inventory. It includes every arm, repetition and failure, excluding warm-ups, scripted checks and direct commands.",
        "",
        "**The clearest use case is repeated data.** With a local Qwen3 4B model choosing a CI tool, the compact log used 23.9% fewer tokens and took 8.7% less time. Both formats scored 96/96. When the task changed to proposing a Python repair, the compact log lost six correct answers.",
        "",
        "| Passed | Timing unclear | Failed |",
        "|---:|---:|---:|",
        f"| {verdicts.count('positive')} | {verdicts.count('inconclusive')} | {verdicts.count('failed')} |",
        "",
        "A pass requires fewer tokens and less time across all pairs **and** pairs correct in both formats. The lower 95% bound on time saved must be positive in both sets. A lost pass, a new unsafe proposal or an extra turn at equal or better correctness fails the comparison. A timing interval that includes zero can leave an otherwise passing result unclear.",
        "",
        "### What a token count misses",
        "",
        "| Check on the complete runs | Primary comparisons |",
        "|---|---:|",
        f"| Fewer tokens | {counts['FEWER_TOKENS']} of {counts['STUDIES']} |",
        f"| Less elapsed time | {counts['LESS_TIME']} of {counts['STUDIES']} |",
        f"| Both totals fell | {counts['BOTH']} of {counts['STUDIES']} |",
        f"| Both fell but an answer, risk or turn check failed | {counts['BOTH_FLAGGED']} of {counts['BOTH']} |",
        "",
        f"**{counts['EVER_LOST']} studies lost a previously correct answer.** In {counts['MASKED']} of them, total accuracy stayed the same or improved because different questions passed. In the full archive, {counts['MORE_TURNS']} studies had extra turns at equal or better accuracy and {counts['NEW_RISK']} had a new risky reply. These counts overlap. A risky reply is a scoring flag. It does not mean a tool ran.",
        "",
        "The signed percentages below refer to changes in total tokens and elapsed time. **A minus sign means a reduction.** The last numeric column gives the paired 95% interval for the elapsed change. Lost and gained count individual passes that changed. Extra counts flagged pairs. The studies overlap in tasks and use different timing boundaries. Their pass count does not estimate success on a new workflow.",
        "",
        "## 01–29 · Original archive",
        "",
        "These rows use the primary `brief` comparison for each study. Studies 7 and 8 use the designated edit subset. The routing comparison against English in the PDF is secondary. In studies 23 and 24 the benchmark initiated the MCP call. In study 29 the model chose the tool.",
    ]
    for i, (key, (title, link)) in enumerate(main.items(), 1):
        if i == 30:
            output += [
                "",
                "## 30–32 · Fresh CLI processes",
                "",
                "A local Qwen3 4B model used Claude Code in bare mode. The timer includes startup and shutdown. The comparisons start with an original test log, a full JSON symbol index and original Ruff JSON, respectively.",
            ]
        if i in (1, 30):
            output += [
                "",
                "| # | Study | Correct | Lost / gained | Extra | Tokens | Time | 95% interval | Result |",
                "|---:|---|---:|---:|---:|---:|---:|---:|---|",
            ]
        comp = data[key]
        s = comp["all"]
        a, b = s["base"], s["candidate"]
        interval = s["time_ci"]
        span = f"{signed(interval[1])} to {signed(interval[0])}" if interval else "—"
        verdict = {"positive": "Passed", "failed": "Failed", "inconclusive": "Unclear"}[
            comp["verdict"]
        ]
        cells = [
            str(i),
            f"[{title}]({link})",
            f"{a['ok']} → {b['ok']} / {b['n']}",
            f"{len(comp['lost'])} / {len(comp['gained'])}",
            str(len(comp["extra_turns"])),
            signed(s["token_saving"]),
            signed(s["time_saving"]),
            span,
            verdict,
        ]
        output.append("| " + " | ".join(cells) + " |")
    output += [
        "",
        "## Can the model use a smaller vocabulary?",
        "",
        VOCAB_INTRO,
        "",
        "| " + " | ".join(VOCAB_TITLE) + " |",
        "|---|---|---:|---:|---:|---:|---:|",
        *("| " + " | ".join(cells) + " |" for cells in vocabulary()),
        "",
        VOCAB_NOTE,
        "",
        "[Constrained replies](../../results/selection/report.md) · [Instruction-only replies](../../results/instructions/report.md)",
        "",
        "## Did running order matter?",
        "",
        "For each task we ran both format orders. Each column below sums candidate time minus original time across the pairs in that order. A minus sign means the candidate took less time. For the CI workflow the saving appeared in both orders, but its size changed. The two orders contain the same tasks. They are not independent replications.",
        "",
        "| Comparison | Pairs per order | Original ran first | Candidate ran first | Combined change |",
        "|---|---:|---:|---:|---:|",
        *orders(data),
        "",
        "## Explore the controls",
        "",
        f"The [CSV](benchmarks.csv) has {len(data):,} comparisons in two scopes. Filter `primary` to `1` and `scope` to `all` to reproduce these tables. CSV savings use the opposite sign, with positive values for savings. See the [column definitions](../reproducing.md#using-the-combined-csv).",
        "",
        "[Client delivery checks](../delivery.md) measure scripted requests without inference. [Readiness criteria](../stability.md) explain why these findings remain local and task-specific.",
        "",
    ]
    return "\n".join(output)


def csv_text(data):
    main = primaries()
    rows = []
    for (study, group, key), comp in data.items():
        for scope in ("all", "same"):
            result = comp[scope]
            base, candidate = key.split("-", 1) if study.startswith("native-") else (key, "wire")
            row = dict(
                study=study,
                group=group,
                base=base,
                candidate=candidate,
                scope=scope,
                primary=int((study, group, key) in main),
            )
            for name in ("base", "candidate"):
                for metric in DATA_FIELDS:
                    row[name + "_" + metric] = result[name][metric]
            lo, hi = result["time_ci"] or (None, None)
            row.update(
                faster_pairs=result["faster"],
                tokens_saved_pct=result["token_saving"],
                time_saved_pct=result["time_saving"],
                time_low_pct=lo,
                time_high_pct=hi,
            )
            row.update({name: len(comp[name]) if scope == "all" else None for name in FLAGS})
            for order in ("baseline-first", "candidate-first"):
                name = order.replace("-", "_")
                row[name + "_seconds_saved"] = (
                    -by_order(comp)[order]["elapsed_seconds"] if scope == "all" else None
                )
            row["comparison_verdict"] = comp["verdict"]
            rows.append(row)
    text = io.StringIO()
    writer = csv.DictWriter(text, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return text.getvalue()


def signed(change):
    return f"{-change:+.1f}%".replace("-", "−")


def tr(cells):
    def cell(x):
        kind = {"Passed": "ok", "Unclear": "warn", "Failed": "bad"}.get(x)
        tag = f'<td class="{kind}">' if kind else "<td>"
        return tag + escape(str(x)) + "</td>"

    return "<tr>" + "".join(map(cell, cells)) + "</tr>"


def comparison_table(data, items, group):
    lines = []
    for study, key, title in items:
        comp = data[study, group, key]
        stats = comp["all"]
        a, b = stats["base"], stats["candidate"]
        score = f"{a['ok']} → {b['ok']} / {b['n']}"
        label = {"positive": "Passed", "inconclusive": "Unclear", "failed": "Failed"}[
            comp["verdict"]
        ]
        lines.append(
            tr(
                [
                    title,
                    score,
                    len(comp["lost"]),
                    len(comp["extra_turns"]),
                    signed(stats["token_saving"]),
                    signed(stats["time_saving"]),
                    label,
                ]
            )
        )
    return "\n".join(lines)


def totals():
    turns = tokens = attempts = 0
    dirs = [p.parent for p in ROOT.glob("*/config.json")] + [
        ROOT / d for d in ("native-cli", "native-navigation", "native-diagnostics")
    ]
    for folder in dirs:
        native = folder.name.startswith("native-")
        for line in (folder / "observations.jsonl").read_text().splitlines():
            r = json.loads(line)
            attempts += 1
            turns += len(r["trace"]) if native else r["turns"]
            tokens += (
                sum(t["input"] + t["output"] for t in r["trace"])
                if native
                else r["prompt_tokens"] + r["completion_tokens"]
            )
    return dict(
        STUDIES=len(dirs), TURNS=f"{turns:,}", ATTEMPTS=f"{attempts:,}", TOKENS=f"{tokens:,}"
    )


def requests():
    captures = json.loads((ROOT / "client-delivery.json").read_text())
    mac = next(
        c
        for c in captures
        if c["release"] == VERSION and c["platform"] == "macOS arm64" and c["run"] == 1
    )
    rows = []
    bars = []
    for name, title in CLIENTS.items():

        def counts(n, host=name):
            r = next(
                x
                for x in mac["observations"]
                if x["mode"] == "filtered" and x["host"] == host and x["rows"] == n
            )
            a, b = projected(r)
            return a, b, 100 * (1 - b / a), r["requests"]

        a, b, small, _ = counts(12)
        x, y, big, n = counts(128)
        rows.append(
            tr([title, n, f"{a:,} → {b:,}", f"{small:.1f}%", f"{x:,} → {y:,}", f"{big:.1f}%"])
        )
        bars.append(
            f'<div class="bar"><b>{escape(title)}</b><div class="track"><i style="width:{big * 2:.3f}%"></i></div><strong>{big:.1f}%</strong></div>'
        )
    receipts = [x for c in captures for x in c["observations"]]
    return dict(
        RECEIPTS=len(receipts),
        DENIED=sum(x["mode"] == "denied" for x in receipts),
        DELIVERED=sum(x.get("restored", False) for x in receipts),
        REQUESTS="".join(rows),
        BARS="".join(bars),
    )


def components():
    run = read("labellogs")["All tasks"]["summary"]
    rows = []
    for name, title in (
        ("brief", "Original log"),
        ("engine", "Caveman Engine"),
        ("trim", "Caveman trim-2"),
        ("rtk", "RTK log"),
        ("lines", "Earlier line template"),
        ("wire", "Glyphwire labels"),
    ):
        s = run[name]
        rows.append(
            tr([title, f"{s['ok']}/{s['n']}", f"{s['tokens']:,}", f"{s['elapsed_seconds']:.2f} s"])
        )
    return "".join(rows)


def contrast(group, title):
    s = group["all"]
    change = signed(s["time_saving"])
    ci = s["time_ci"]
    verdict = {"positive": "Passed", "inconclusive": "Timing unclear", "failed": "Failed"}[
        group["verdict"]
    ]
    span = f"{signed(ci[1])} to {signed(ci[0])}" if ci else "unavailable"
    return f'<div class="note"><span>{title} · {verdict}</span><b>{change}</b><p>Elapsed time, 95% interval<br>{span}</p></div>'


def build():
    data = {(study, group, key): comp for study, group, key, comp in comparisons()}
    value = data["workflow", "All tasks", "brief"]["all"]
    direct = read("native-navigation")["direct"]
    local = json.loads((ROOT / "verified-edits.json").read_text())["counts"]
    cards = [
        ("native-cli", "raw-labels", "Repair"),
        ("native-navigation", "index-installed", "Search"),
        ("native-diagnostics", "raw-fields", "Ruff"),
    ]
    outcomes = [data[key]["verdict"] for key in primaries()]
    replacements = {
        **totals(),
        **screening(data),
        "PASSED": outcomes.count("positive"),
        "UNCERTAIN": outcomes.count("inconclusive"),
        "FAILED": outcomes.count("failed"),
        **requests(),
        "VER": VERSION,
        "LOGO": LOGO,
        "CSS": (SOURCE / "style.css").read_text(),
        "STUDY_TABLE": comparison_table(data, STUDIES, "All tasks"),
        "NATIVE_TABLE": comparison_table(data, NATIVE, "all"),
        "COMPONENTS": components(),
        "VOCAB_TABLE": "".join(tr(values) for values in vocabulary()),
        "VOCAB_HEAD": "".join(f"<th>{title}</th>" for title in VOCAB_TITLE),
        "VOCAB_INTRO": VOCAB_INTRO,
        "VOCAB_NOTE": VOCAB_NOTE,
        "CARDS": "".join(contrast(data[study, "all", pair], title) for study, pair, title in cards),
        "LOOKUPS": direct["verified"],
        "LOOKUP_MEDIAN": f"{direct['p50']:.3f}",
        "WORK_BASE": f"{value['base']['tokens']:,}",
        "WORK_AFTER": f"{value['candidate']['tokens']:,}",
        "WORK_RATE": signed(value["token_saving"]),
        "WORK_TIME": signed(value["time_saving"]),
        "TIME_A": f"{value['base']['elapsed_seconds']:.2f}",
        "TIME_B": f"{value['candidate']['elapsed_seconds']:.2f}",
        "FASTER": value["faster"],
        "SLOWER": value["base"]["n"] - value["faster"],
        "FASTER_SHARE": 100 * value["faster"] / value["base"]["n"],
        "LOW": f"{value['time_ci'][0]:.1f}",
        "HIGH": f"{value['time_ci'][1]:.1f}",
        "UNSEEN": f"{local['original_unseen']:,}",
        "COMPARISONS": len(data),
    }
    html = (SOURCE / "index.html").read_text()
    for key, val in replacements.items():
        html = html.replace("__" + key + "__", str(val))
    if "__" in html:
        raise ValueError("unresolved template field")
    return html, csv_text(data), markdown(data, replacements)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    html, table, overview = build()
    if not args.check:
        SITE.mkdir(parents=True, exist_ok=True)
    for path, content in (("index.html", html), ("benchmarks.csv", table), ("README.md", overview)):
        target = SITE / path
        if args.check:
            if target.read_text() != content:
                raise SystemExit(f"{target} is stale")
        else:
            target.write_text(content, encoding="utf-8")
    print(len(table.splitlines()) - 1, "summary CSV rows, two scopes per comparison")


if __name__ == "__main__":
    main()
