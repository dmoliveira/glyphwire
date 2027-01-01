"""Create a social card showing the paired two-file study."""

from pathlib import Path

from glyphwire._json import load


def card(report):
    group = report["groups"]["multi"]
    totals = group["totals"]
    max_tokens = max(v["tokens"] for v in totals.values())
    rows = []
    for key, label in (("paths", "On demand"), ("auto", "Automatic")):
        values = totals[key]
        pct = 100 * values["tokens"] / max_tokens
        cls = "row feature" if key == "auto" else "row"
        rows.append(
            f"""<div class="{cls}"><span>{label}</span><div class="rail"><div class="bar" style="width:{pct:.3f}%"></div></div><span>{values["tokens"]:,}</span><span>{values["first_correct"]}/8</span></div>"""
        )
    tokens = group["saved"]["tokens"]
    seconds = group["saved"]["seconds"]
    passed = sum(a["passed"] for a in totals.values())
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?", "Show the signature or look it up?"
        )
    )
    return (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; GLYPHWIRE + RICH &nbsp; 05</small></header>
<h1>Two files to fix.<br><em>One less lookup?</em></h1>
<p>Both agents could look up a function signature on demand. Would showing it in the failure message still save them time?</p>
</div>
<div class="method">
<div class="tag">The experiment</div>
<p>GPT-6 Luna and GPT-6.1 Terra each tackled four two-file repairs twice. We replaced Python keyword labels in real source snapshots. A repair passed only if it restored both files exactly and met the tool checks.</p>
</div>
<div class="chart">
<div class="row labels"><span>8 runs per format</span><span>Total model tokens</span><span>Tokens</span><span>1st pass</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>{abs(tokens):.1f}%</strong>{"fewer" if tokens > 0 else "more"} total tokens</div>
<div><strong>{abs(seconds):.1f}%</strong>{"less" if seconds > 0 else "more"} elapsed time</div>
<div><strong>{passed}/16</strong>final repairs passed</div>
</div>
<p class="note">Model requests went from {totals["paths"]["turns"]} to {totals["auto"]["turns"]}. Total tokens include cache reads. Uncached input went from {totals["paths"]["uncached_input"]:,} to {totals["auto"]["uncached_input"]:,} tokens. These are seeded errors with one run per condition. Eight additional control sessions are excluded.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>4 issues &nbsp;×&nbsp; 2 models &nbsp;×&nbsp; 2 formats</span></footer>
</main></html>
"""
    )


if __name__ == "__main__":
    folder = Path("results/imports")
    (folder / "card.html").write_text(card(load((folder / "summary.json").read_text())))
