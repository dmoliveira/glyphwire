"""Build the self-contained Study 21 explorer and its share materials."""

import json
from pathlib import Path

from .__main__ import details
from .cases import DATA, calls
from .protocol import ARMS, PINS
from .sources import OUT, read
from .tables import NAMES, extra, gates, make, notices

PUBLIC = "https://github.com/dmoliveira/glyphwire/tree/research/checked-edits/results/edits"


def conclusion(report):
    c = report["comparisons"]["full_trim"]
    passes = f"Trimmed lines passed {c['candidate']}/{c['n']} repairs and full lines passed {c['base']}/{c['n']}."
    if c["speed"]:
        timing = "Both models also finished faster on shared successes."
    else:
        timing = "The comparison did not clear our speed criteria."
    return passes + " " + timing


def card(report):
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?",
            "How much of a patch should an agent write?",
        )
    )
    t = report["totals"]
    c = report["comparisons"]["full_trim"]
    bars = []
    for k in ARMS:
        v = t[k]
        width = 100 * v["tokens"] / max(x["tokens"] for x in t.values())
        css = "row feature" if k == "trim" else "row"
        bars.append(
            f'<div class="{css}"><span>{NAMES[k]}</span><div class="rail"><div class="bar" style="width:{width:.4f}%"></div></div><span>{v["tokens"]:,}</span><span>{v["passed"]}/{v["n"]}</span></div>'
        )
    a, b, d = (c["saved"][key] for key in ("tokens", "input", "elapsed"))
    return (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; CHECKED EDITS &nbsp; / &nbsp; 21</small></header>
<h1>How much of a patch<br><em>should an agent write?</em></h1>
<p>Keeping line numbers paid off. When agents quoted exact text, three retries erased the savings from a shorter prompt.</p>
</div>
<div class="method">
<div class="tag">24 historical bugs × 2 models × 3 formats</div>
<p>We tested GPT-6 Luna and GPT-6.1 Terra on 14 projects. Each repair got seven live checks and one possible retry. Independent cases graded the result.</p>
</div>
<div class="chart">
<div class="row labels"><span>Format</span><span>Input + output</span><span>Tokens</span><span>Passed</span></div>
{"".join(bars)}
</div>
<div class="numbers">
<div><strong>{abs(a):.1f}%</strong>{"fewer" if a >= 0 else "more"} total tokens</div>
<div><strong>{abs(b):.1f}%</strong>{"fewer" if b >= 0 else "more"} input tokens</div>
<div><strong>{abs(d):.1f}%</strong>{"less" if d >= 0 else "more"} measured time</div>
</div>
<p class="note">Trimmed vs full lines, including retries. Independent tests caught {t["trim"]["escapes"]} missed errors in the trimmed group. Host load varied and the time difference was inconclusive.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Study 21 &nbsp; / &nbsp; Checked edits</span></footer>
</main></html>
"""
    )


def draft(report):
    t = report["totals"]
    c = report["comparisons"]["full_trim"]

    def line(k):
        return f"{NAMES[k]}   {t[k]['tokens']:,} tokens · {t[k]['passed']}/48 passed"

    wording = "saved" if c["saved"]["tokens"] >= 0 else "cost an extra"
    return f"""Our shortest prompts lost their token advantage in three retries.

One of the bugs we tested produced “1.5 hour” instead of “1.5 hours”. The pluralizer rounded the count down before checking whether it was one.

GPT-6 Luna sent this entire patch in our exact-text format.

[["math.floor(float(count))","float(count)"]]

The host found the unique match, applied the replacement in memory and ran the checks.

We tested GPT-6 Luna and GPT-6.1 Terra on 24 historical Python bugs from 14 open-source projects. Each model saw each bug in three formats. We counted {report["attempts"]} primary requests, including every retry.

{line("full")}
{line("trim")}
{line("literal")}

Keeping the line numbers and hiding docstrings, blank lines and standalone comments {wording} {abs(c["saved"]["tokens"]):.1f}% of total tokens against full lines. No retries. Quoting exact text saved another {t["trim"]["input"] - t["literal"]["input"]:,} input tokens but used {t["literal"]["output"] - t["trim"]["output"]:,} more output tokens after retries.

All 48 trimmed patches passed seven local checks. Independent tests caught {t["trim"]["escapes"]} mistakes. One was a command-line help bug. The fix worked for ordinary arguments, then wrapped the same argument in a second set of brackets when it was marked as deprecated.

We gave the agents a known function and a failing example. We reserved 312 additional cases for independent grading. These are small, localized repairs, and the speed comparison was inconclusive.

The dashboard lets you inspect every prompt, response, diff and failure.

{PUBLIC}

#CodingAgents #LLMEvaluation #OpenSource
"""


def assets():
    report = read("summary")
    selection = read("selection")
    rows = report["rows"]
    data = dict(
        trace=details(),
        rows=rows,
        selection=selection,
        totals=report["totals"],
        comparisons=report["comparisons"],
        limits=report["limits"],
        attempts=report["attempts"],
        diagnostic=report["diagnostic"],
        conclusion=conclusion(report),
        example=next(
            (r["job"] for r in rows if r["escapes"] and r["arm"] == "literal"),
            next(
                (r["job"] for r in rows if r["escapes"]),
                next((r["job"] for r in rows if r["retries"]), 3),
            ),
        ),
        tasks={
            k: dict(
                repo=v["slug"].split("/")[-1],
                symbol=v["symbol"],
                issue=DATA[k][0],
                hidden=len(calls(k)) - 7,
                url=f"https://github.com/{v['slug']}/commit/{v['fix']}",
            )
            for k, v in PINS.items()
        },
    )
    page = Path(__file__).with_name("explorer.html").read_text()
    page = page.replace("__PUBLIC__", PUBLIC).replace(
        "__FILES__", PUBLIC.replace("/tree/", "/blob/")
    )
    page = page.replace("__D3__", Path("bench/vendor/d3.min.js").read_text())
    page = page.replace("__DATA__", json.dumps(data, separators=(",", ":")).replace("<", r"\u003c"))
    return {
        "index.html": page,
        "card.html": card(report),
        "linkedin.txt": draft(report),
        "TABLES.md": make(report) + gates(report, selection) + extra(report, selection),
        "NOTICES.md": notices(),
    }


if __name__ == "__main__":
    for name, content in assets().items():
        (OUT / name).write_text(content)
