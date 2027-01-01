"""Build a portable chart from the verified benchmark summary."""

import json
from pathlib import Path

from .study import ARMS, OUT

LABELS = ["Full report", "Local only", "Local + routing"]


def render():
    data = json.loads((OUT / "summary.json").read_text())
    gains = data["comparisons"]["plain-routed"]["saved"]
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?", "Who should restore the label?"
        )
    )
    rows = []
    for a, label in zip(ARMS, LABELS, strict=True):
        r = data["totals"][a]
        pct = r["tokens"] * 100 / max(v["tokens"] for v in data["totals"].values())
        cls = "row feature" if a == "routed" else "row"
        rows.append(
            f"""<div class="{cls}"><span>{label}</span><div class="rail"><div class="bar" style="width:{pct}%"></div></div><span>{r["tokens"]:,}</span><span>{r["passed"]}/12</span></div>"""
        )
    card = (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; PYTHON &nbsp; / &nbsp; 12</small></header>
<h1>One possible label?<br><em>Skip that question.</em></h1>
<p>We hid keyword labels in six Python packages. Luna and Terra had to restore each file exactly from a list of allowed names.</p>
</div>
<div class="method">
<div class="tag">36 live trials</div>
<p>Each package had eight broken calls. The host could fill singletons locally, then choose how to show the remaining calls to the model.</p>
</div>
<div class="chart">
<div class="row labels"><span>12 runs per path</span><span>Input + output</span><span>Tokens</span><span>Exact</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>26/48</strong>calls with one choice</div>
<div><strong>{gains["tokens"]:.1f}%</strong>fewer tokens</div>
<div><strong>{data["totals"]["routed"]["sites"]}/96</strong>calls restored</div>
</div>
<p class="note">First vs last row. Each model saw the same six tasks. The host knew which labels belonged to each call. A valid set can still be in the wrong order. We checked the original files before scoring.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Study 12 &nbsp; / &nbsp; Keyword repair</span></footer>
</main></html>
"""
    )
    (OUT / "card.html").write_text(card)
    groups = {
        "All trials": data["totals"],
        **data["models"],
        **{k: v["totals"] for k, v in data["tasks"].items()},
    }
    payload = dict(
        labels=LABELS,
        groups=groups,
        misses=data["misses"],
        layouts={k: v["layout"] for k, v in data["tasks"].items()},
    )
    page = (
        Path(__file__)
        .with_name("explorer.html")
        .read_text()
        .replace("__DATA__", json.dumps(payload).replace("<", r"\u003c"))
    )
    (OUT / "index.html").write_text(
        page.replace("__D3__", Path("bench/vendor/d3.min.js").read_text())
    )


if __name__ == "__main__":
    render()
