"""Create a social card showing the focused-context study."""

from pathlib import Path

from glyphwire._json import load


def card(report):
    group = report["groups"]["combined"]
    totals = group["totals"]
    max_tokens = max(v["tokens"] for v in totals.values())
    rows = []
    for key, label in (("auto", "Line hint"), ("calls", "Exact calls"), ("keys", "Calls + names")):
        values = totals[key]
        pct = 100 * values["tokens"] / max_tokens
        cls = "row feature" if key == "keys" else "row"
        rows.append(
            f"""<div class="{cls}"><span>{label}</span><div class="rail"><div class="bar" style="width:{pct:.3f}%"></div></div><span>{values["tokens"]:,}</span><span>{values["first_correct"]}/12</span></div>"""
        )
    tokens = group["saved"]["tokens"]
    seconds = group["saved"]["seconds"]
    passed = sum(a["passed"] for a in totals.values())
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?",
            "How much context does a repair need?",
        )
    )
    return (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; GLYPHWIRE + RICH &nbsp; 06</small></header>
<h1>Smaller context.<br><em>Fewer requests?</em></h1>
<p>Can an agent repair a Python call from the call itself and a short list of valid keyword names?</p>
</div>
<div class="method">
<div class="tag">The experiment</div>
<p>Luna and Terra restored missing keyword labels. We compared a line-based signature hint with two alternatives. Both showed the failing calls. One also listed keyword names.</p>
</div>
<div class="chart">
<div class="row labels"><span>12 runs per format</span><span>Total model tokens</span><span>Tokens</span><span>1st pass</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>{abs(tokens):.1f}%</strong>{"fewer" if tokens > 0 else "more"} total tokens</div>
<div><strong>{abs(seconds):.1f}%</strong>{"less" if seconds > 0 else "more"} elapsed time</div>
<div><strong>{passed}/36</strong>final repairs passed</div>
</div>
<p class="note">Percentages compare calls + names with the line hint. Uncached input went from {totals["auto"]["uncached"]:,} to {totals["keys"]["uncached"]:,} tokens. Total tokens include cache reads. Six seeded tasks, one run per model and format.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>6 issues &nbsp;×&nbsp; 2 models &nbsp;×&nbsp; 3 formats</span></footer>
</main></html>
"""
    )


if __name__ == "__main__":
    folder = Path("results/focused")
    (folder / "card.html").write_text(card(load((folder / "summary.json").read_text())))
