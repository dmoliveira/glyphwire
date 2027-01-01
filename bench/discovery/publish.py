"""Render the offline study and share graphic."""

import json
from pathlib import Path

from .scan import OUT

LABELS = ["Every row", "Reuse identical", "Extra context"]


def render():
    data = json.loads((OUT / "followup.json").read_text())
    primary = json.loads((OUT / "summary.json").read_text())
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?", "When identical rows disagree"
        )
    )
    rows = []
    for label, r in zip(LABELS, data["totals"].values(), strict=True):
        pct = r["tokens"] * 100 / max(v["tokens"] for v in data["totals"].values())
        rows.append(
            f"""<div class="row"><span>{label}</span><div class="rail"><div class="bar" style="width:{pct}%"></div></div><span>{r["tokens"]:,}</span><span>{r["correct"]}/162</span></div>"""
        )
    card = (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; PYTHON &nbsp; / &nbsp; 13</small></header>
<h1>Same input.<br><em>Different answer.</em></h1>
<p>Two Python calls looked identical after compression. The original source needed a different keyword in each.</p>
</div>
<div class="method">
<div class="tag">15 packages · 5,407 calls</div>
<p>Function signatures uniquely identified 315 missing labels. We asked Luna and Terra to handle the 81 calls with multiple legal choices.</p>
</div>
<div class="chart">
<div class="row labels"><span>12 runs per path</span><span>Input + output</span><span>Tokens</span><span>Correct</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>{primary["comparison"]["saved"]["tokens"]:.1f}%</strong>fewer tokens with reuse</div>
<div><strong>{primary["gains"]}</strong>answers corrected</div>
<div><strong>{primary["losses"]}</strong>new errors</div>
</div>
<p class="note">First two rows compared on the same calls. Reuse improved aggregate accuracy but lost two correct answers. Extra context was a later experiment on the same sample. Each model saw the same 81 calls.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Study 13 &nbsp; / &nbsp; Keyword discovery</span></footer>
</main></html>
"""
    )
    (OUT / "card.html").write_text(card)
    payload = dict(
        labels=LABELS,
        groups={"Both models": data["totals"], **data["models"]},
        packages=primary["packages"],
        agreement=data["agreement"],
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
