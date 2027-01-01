"""Build a share graphic and an offline D3 report from the recorded scores."""

import json
from pathlib import Path

from .study import OUT


def render():
    data = json.loads((OUT / "summary.json").read_text())
    control = json.loads((OUT / "control.json").read_text())
    totals = data["totals"]
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?",
            "Can we share evidence without sharing answers?",
        )
    )
    rows = []
    for key, label in (("flat", "Flat rows"), ("adaptive", "Shared evidence")):
        r = totals[key]
        pct = r["tokens"] * 100 / max(v["tokens"] for v in totals.values())
        rows.append(
            f"""<div class="row"><span>{label}</span><div class="rail"><div class="bar" style="width:{pct}%"></div></div><span>{r["tokens"]:,}</span><span>{r["correct"]}/162</span></div>"""
        )
    a, b = totals.values()
    card = (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; PYTHON &nbsp; / &nbsp; 14</small></header>
<h1>Share the evidence.<br><em>Keep each decision.</em></h1>
<p>Can we shorten repeated code reports while letting the model make a separate decision for every call?</p>
</div>
<div class="method">
<div class="tag">24 matched trial runs</div>
<p>Luna and Terra each saw 81 ambiguous Python calls in two layouts. Both kept every location and allowed the model to abstain.</p>
</div>
<div class="chart">
<div class="row labels"><span>12 runs per path</span><span>Input + output</span><span>Tokens</span><span>Correct</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>{data["comparison"]["saved"]["tokens"]:.1f}%</strong>fewer tokens</div>
<div><strong>{a["wrong"]} → {b["wrong"]}</strong>wrong answers</div>
<div><strong>{a["abstain"]} → {b["abstain"]}</strong>abstentions</div>
</div>
<p class="note">Both layouts reconstructed exactly. The grouped layout lost {data["lost"]} previously correct predictions. These are repeat tests on known cases from Study 13. They do not measure end-to-end coding speed.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Study 14 &nbsp; / &nbsp; Shared evidence</span></footer>
</main></html>
"""
    )
    (OUT / "card.html").write_text(card)
    groups = {
        "Both models": totals,
        **data["models"],
        **{f"Batch {i}": b["totals"] for i, b in enumerate(data["batches"], 1)},
    }
    payload = dict(
        control=control["totals"],
        agreement=control["agreement"],
        groups=groups,
        exceptions=data["exceptions"],
        batches=data["batches"],
    )
    template = Path(__file__).with_name("explorer.html").read_text()
    page = template.replace("__DATA__", json.dumps(payload).replace("<", r"\u003c"))
    (OUT / "index.html").write_text(
        page.replace("__D3__", Path("bench/vendor/d3.min.js").read_text())
    )


if __name__ == "__main__":
    render()
