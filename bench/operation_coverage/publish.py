"""Render the share card and offline chart from verified observations."""

import json
from pathlib import Path
from statistics import median

from .operations import OUT
from .report import analyze


def render():
    s = analyze((OUT / "trials.jsonl").read_bytes())
    if json.loads(json.dumps(s)) != json.loads((OUT / "summary.json").read_text()):
        raise ValueError("stale summary")
    t = s["totals"]
    rows = []
    for name, model in zip(("Luna", "Terra"), s["models"].values(), strict=True):
        pct = model["tokens"] * 100 / max(m["tokens"] for m in s["models"].values())
        rows.append(
            f"""<div class="row"><span>{name}</span><div class="rail"><div class="bar" style="width:{pct}%"></div></div><span>{model["tokens"]:,}</span><span>{model["correct"]}/8</span></div>"""
        )
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?",
            "What if the report already has the answer?",
        )
    )
    card = (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; PYTHON &nbsp; / &nbsp; 09</small></header>
<h1>Already in the report.<br><em>Why ask again?</em></h1>
<p>Eight exact questions about Python projects. How much does it cost to ask a model to read the answer?</p>
</div>
<div class="method">
<div class="tag">The experiment</div>
<p>We gave two coding agents and a local function the same rows about formatting, type errors, imports and dependencies.</p>
</div>
<div class="chart">
<div class="row labels"><span>8 questions</span><span>Total model tokens</span><span>Tokens</span><span>Exact</span></div>
{"".join(rows)}
<div class="row feature"><span>Local query</span><div class="rail"></div><span>0</span><span>8/8</span></div>
</div>
<div class="numbers">
<div><strong>{t["tokens"]:,}</strong>tokens across both agents</div>
<div><strong>{t["requests"]}</strong>model requests</div>
<div><strong>0</strong>requests for local queries</div>
</div>
<p class="note">We chose eight supported questions after inspecting the reports. The host already knew each operation and target. Preparing evidence and interpreting free text are separate costs. These results apply only to this step.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>55 files &nbsp; / &nbsp; 4 packages</span></footer>
</main></html>
"""
    )
    (OUT / "card.html").write_text(card)
    s["prep"] = median(json.loads((OUT / "preparation.json").read_text())["seconds"])
    s["warm"] = median(json.loads((OUT / "timing.json").read_text())["microseconds_per_batch"])
    template = Path(__file__).with_name("explorer.html").read_text()
    page = template.replace("__DATA__", json.dumps(s).replace("<", r"\u003c"))
    (OUT / "index.html").write_text(
        page.replace("__D3__", Path("bench/vendor/d3.min.js").read_text())
    )


if __name__ == "__main__":
    render()
