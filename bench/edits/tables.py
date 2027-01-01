"""Generate public Markdown from recorded results only."""

from .cases import calls
from .protocol import PINS
from .report import summary
from .sources import read

NAMES = dict(full="Full lines", trim="Trimmed lines", literal="Exact text")


def notices():
    lines = [
        "# Source guide and notices",
        "",
        "Each row identifies the change, its parent function, and the tests in the maintainer revision. The executable cases are adaptations and additional probes written for Glyphwire. They compare the two extracted function bodies in a small adapter. These are not runs of the complete upstream suites.",
        "",
        "Original excerpts and edits derived from them retain the applicable upstream terms. See the linked source revisions and local notices, including the MPL notice for relevant tqdm excerpts. D3 license text is embedded in the HTML. The original Glyphwire tooling uses the repository MIT license.",
        "",
        "| Issue | Original function | Maintainer fix | Test sources | Notices |",
        "|---|---|---|---|---|",
    ]
    for k, p in PINS.items():
        base = "https://github.com/" + p["slug"]
        url = f"{base}/blob/{p['parent']}/{p['source']}#L{p['before']['start']}"
        tests = " · ".join(
            f"[{name.split('/')[-1]}]({base}/blob/{p['fix']}/{name})" for name in p["tests"]
        )
        seen = set()
        links = []
        for file, entry in p["notices"].items():
            name = entry["path"]
            if name in seen:
                continue
            seen.add(name)
            links.append(f"[{file.split('/')[-1]}]({name})")
        lines.append(
            f"| {k} | [{p['slug']} / ¶{p['symbol']}¶]({url}) | [{p['fix'][:8]}]({base}/commit/{p['fix']}) | {tests} | {' · '.join(links)} |"
        )
    return "\n".join(lines).replace("¶", chr(96)) + "\n"


def make(results):
    refs = read("reference")
    lines = [
        "# Study 21 · Costs and checks",
        "",
        "One job covers one issue on one model with one starting format and at most one genuine second call. All input and output costs include rejected replies. A pass requires the final patch to clear the live and held-out checks. A miss is an accepted patch that fails an independent case.",
        "",
        "| Model | Format | First pass | Retries | Recovered | Misses | Final pass | Input | Cached | Output | Total | Time, s |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, group in [("Both", results["totals"]), *results["models"].items()]:
        for k, t in group.items():
            lines.append(
                f"| {label} | {NAMES[k]} | {t['passed'] - t['rescued']}/{t['n']} | {t['retries']} | {t['rescued']} | {t['escapes']} | {t['passed']}/{t['n']} | {t['input']:,} | {t['cached']:,} | {t['output']:,} | {t['tokens']:,} | {t['elapsed']:.2f} |"
            )
    lines += [
        "",
        "## Matched comparisons",
        "",
        "Positive savings favor the second format. Losses, gains and extra turns list job IDs for the second format. Extra turns are flagged when the second format needed another call to achieve equal or better accuracy.",
        "",
        "| First → second | Initial token savings | Final token savings | Input | Output | Faster pairs | Lost | Gained | Extra turns |",
        "|---|---:|---:|---:|---:|---:|---|---|---|",
    ]

    def ids(v):
        return ", ".join(map(str, v)) or "—"

    def label(key):
        return " → ".join(NAMES[t] for t in key.split("_"))

    for k, v in results["comparisons"].items():
        m = v["saved"]
        lines.append(
            f"| {label(k)} | {v['first']['saved']['tokens']:.1f}% | {m['tokens']:.1f}% | {m['input']:.1f}% | {m['output']:.1f}% | {v['less']['elapsed']}/{v['n']} | {ids(v['losses'])} | {ids(v['gains'])} | {ids(v['extra'])} |"
        )
    lines += [
        "",
        "## Sensitivity",
        "",
        "The 95% percentile intervals resample whole issues with both models together, with 100,000 draws and seed 2100. Shared successes include pairs that passed both ways. The project range drops each project in turn.",
        "",
        "| Comparison | Token interval | Savings without one project | Time savings | Time interval | Shared successes | Time savings on shared successes | Interval |",
        "|---|---|---|---:|---|---:|---:|---|",
    ]

    def bounds(vals):
        return f"{min(vals):.1f}% to {max(vals):.1f}%"

    for k, v in results["comparisons"].items():
        project = [m["tokens"] for m in v["leave_project_out"].values()]
        lines.append(
            f"| {label(k)} | {bounds(v['intervals']['tokens'])} | {bounds(project)} | {v['saved']['elapsed']:.1f}% | {bounds(v['intervals']['elapsed'])} | {v['shared']['n']} | {v['shared']['saved']['elapsed']:.1f}% | {bounds(v['shared_intervals']['elapsed'])} |"
        )
    lines += [
        "",
        "## Time including retries",
        "",
        "All measurements are in seconds. The generation clock includes prompt construction and thread setup. The host clock covers parsing and fresh guest execution. The p99 of 48 jobs is their maximum.",
        "",
        "| Format | Phase | Sum | p50 | p95 | p99 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for k, t in results["totals"].items():
        for phase in ("generation", "gate", "elapsed"):
            times = [t[phase], *t[phase + "_quantiles"].values()]
            lines.append(
                f"| {NAMES[k]} | {phase} | " + " | ".join(f"{n:.2f}" for n in times) + " |"
            )
    lines += [
        "",
        "## By issue",
        "",
        "Each entry shows final passes out of two models and total tokens. The last two columns report independent case counts and how many of those cases distinguished the parent from the maintainer version.",
        "",
        "| Issue | Full lines | Trimmed lines | Exact text | Reserved | Changed |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for k in PINS:
        block = summary([r for r in results["rows"] if r["task"] == k])
        row = " | ".join(f"{t['passed']}/2 · {t['tokens']:,}" for t in block.values())
        lines.append(f"| {k} | {row} | {len(calls(k)) - 7} | {len(refs[k]['changes']) - 1} |")
    return "\n".join(lines) + "\n"


def gates(results, selection):
    lines = [
        "",
        "## Which checks caught a problem?",
        "",
        "The table scores every real primary attempt independently, including the first answer when a retry was needed. No new retry is inferred. Later rows can only reject more candidates.",
        "",
        "| Checks applied | Accepted | Accepted but failed held-out checks |",
        "|---|---:|---:|",
    ]
    for key, title in (
        ("1", "Example only"),
        ("3", "Example + two ordinary"),
        ("7", "All seven live checks"),
    ):
        v = results["limits"][key]
        lines.append(f"| {title} | {v['accepted']} | {v['hidden_failures']} |")
    d = results["diagnostic"]
    lines += [
        "",
        "## Triggered diagnostic retries",
        "",
        "The new no-feedback control ran later on the same first failed jobs, up to one per issue and model and twelve total. The table covers second calls only. New controls do not enter the primary ledger.",
        "",
        "| Message | Requests | Tokens | Passes |",
        "|---|---:|---:|---:|",
    ]
    for key, title in [("feedback", "Failed edit and diagnostic"), ("plain", "No feedback")]:
        v = d[key]
        lines.append(f"| {title} | {v['n']} | {v['tokens']:,} | {v['passed']} |")
    if not d["pairs"]:
        lines += ["", "No live failure qualified. There is no feedback comparison to interpret."]
    lines += [
        "",
        "## Separate check-selection experiment",
        "",
        f"We tested {selection['training']} variants of the parent and {selection['evaluation']} variants of the maintainer version. Of the latter, {selection['eligible_before_dedup']} passed the supplied example and failed at least one independent case before collapsing identical outcomes within each issue. The selector chose a different pair on {selection['changed']} issues.",
        "",
        "A higher count means more faulty proposals detected. The mean for a random pair is calculated over all 15 pairs. Model results include only first replies that passed the supplied example and failed an independent case. These can include several similar proposals on one bug.",
        "",
        "| Proposals | Eligible | Ordinary two | Selected two | Random two, mean | All six |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for key, title in [
        ("synthetic", "Synthetic, distinct outcomes"),
        ("model", "Real first attempts"),
    ]:
        v = selection[key]
        lines.append(
            f"| {title} | {v['eligible']} | {v['ordinary']} | {v['chosen']} | {v['random']:.1f} | {v['six']} |"
        )
    lines += [
        "",
        "[Protocol](PROTOCOL.md) · [Selection protocol](SELECTION.md) · [Check choices by issue](selection.json) · [Source and test links](NOTICES.md) · [Raw measurements and comparisons](summary.json) · [Reproduce](REPRODUCE.md)",
    ]
    return "\n".join(lines) + "\n"


def extra(report, selection):
    times = read("latency")["summary"]
    counters = read("tokenizers")
    lines = [
        "",
        "## Where visible prompt tokens went",
        "",
        "This attribution uses a separate count of initial messages, one per issue. Each tokenizer encodes the system, developer and user text separately. We leave out the service wrapper, output and retries. These counts cannot replace the provider measurements above.",
        "",
        "| Encoding | Full | Trimmed | Exact | Removed lines with numbers | Remaining line numbers | Shorter instructions |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for enc in ("cl100k_base", "o200k_base"):
        v = counters[enc]["totals"]
        lines.append(
            f"| {enc} | {v['full']:,} | {v['trim']:,} | {v['literal']:,} | {v['prose']:,} | {v['numbering']:,} | {v['instructions']:,} |"
        )
    lines += [
        "",
        "The order matters. The first step charges the numbers and separators of omitted lines to trimming. Removing only the remaining line prefixes is the second step. The last column isolates the difference in edit instructions. [Prompt data per issue](tokenizers.json)",
        "",
        "## Local preview time",
        "",
        f"The in-process preview API replayed {times['replies']} exact-text replies three times. Its structural decision matched the live parser for all {times['n']} observations, including rejections. It reconstructed the same diff where valid. This is a later replay of extracted functions with minimal class wrappers. No model inference, CLI startup, file I/O or guest execution is included. Times are in milliseconds and include interruptions on a busy host.",
        "",
        "| Operation | p50 | p95 | p99 |",
        "|---|---:|---:|---:|",
    ]
    for k, name in (
        ("send_ns", "Build request"),
        ("preview_ns", "Validate reply and show diff"),
        ("total", "Both operations"),
    ):
        lines.append("| " + name + " | " + " | ".join(f"{v:.3f}" for v in times[k].values()) + " |")
    lines += [
        "",
        "[Recorded preview times](latency.json) · [Read-only preview example](REPRODUCE.md)",
        "",
        "## Two additional sensitivity checks",
        "",
        "We added these after initial observations. They do not change the original outcomes or the number of calls.",
        "",
        f"- Ignoring only the class of a raised exception on the actual final attempts would change {len(report['exception_only'])} grades. The affected jobs are "
        + (", ".join(str(x["job"]) for x in report["exception_only"]) or "none")
        + ".",
        f"- Choosing a uniformly random pair independently on each issue would reach at least the selected synthetic score in {selection['random_synthetic']['at_least']:.1%} of possible assignments. We compute the exact distribution of the sum over the 15 possible pairs for each issue. This concerns check choice on fixed data, not the probability of success on future bugs.",
    ]
    return "\n".join(lines) + "\n"
