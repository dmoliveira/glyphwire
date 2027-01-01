"""Render Study 10 from replayed outcomes."""

import json
from pathlib import Path

from .report import OUT, analyze

LABELS = ["Inspect first", "Report upfront", "Local + names", "Local + A/B"]


def render():
    data = analyze(OUT)
    if data != json.loads((OUT / "summary.json").read_text()):
        raise ValueError("summary drift")
    saved = data["comparisons"]["agent-hybrid"]["saved"]
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace("What should a coding agent see when a test fails?", "The cost of asking twice")
    )
    rows = []
    for i, (label, r) in enumerate(zip(LABELS, data["totals"].values(), strict=True)):
        pct = r["tokens"] * 100 / max(v["tokens"] for v in data["totals"].values())
        cls = "row feature" if i == 3 else "row"
        rows.append(
            f"""<div class="{cls}"><span>{label}</span><div class="rail"><div class="bar" style="width:{pct}%"></div></div><span>{r["tokens"]:,}</span><span>{r["passed"]}/8</span></div>"""
        )
    card = (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; PYTHON &nbsp; / &nbsp; 10</small></header>
<h1>One less round trip.<br><em>What does it save?</em></h1>
<p>We gave two coding agents four Python repairs each. Every task had two broken calls and a test for each.</p>
</div>
<div class="method">
<div class="tag">The experiment</div>
<p>Start with the failure report, fix unique cases locally and let the model choose A or B for the rest. Rerun every test.</p>
</div>
<div class="chart">
<div class="row labels"><span>8 runs per path</span><span>Total model tokens</span><span>Tokens</span><span>Passed</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>{saved["tokens"]:.1f}%</strong>fewer tokens</div>
<div><strong>{saved["seconds"]:.1f}%</strong>less elapsed time</div>
<div><strong>24 → 16</strong>model requests</div>
</div>
<p class="note">First vs last row, including setup and final checks. The middle rows are separate controls. Four synthetic tasks are too few to predict performance in a repository.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Luna &nbsp; / &nbsp; Terra</span></footer>
</main></html>
"""
    )
    (OUT / "card.html").write_text(card)
    template = Path(__file__).with_name("explorer.html").read_text()
    payload = dict(labels=LABELS, groups={"Both models": data["totals"], **data["models"]})
    page = template.replace("__DATA__", json.dumps(payload).replace("<", r"\u003c"))
    (OUT / "index.html").write_text(
        page.replace("__D3__", Path("bench/vendor/d3.min.js").read_text())
    )


if __name__ == "__main__":
    render()
