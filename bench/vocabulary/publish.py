"""Render the read-only audit report from replayed observations."""

import json
from pathlib import Path

from .report import OUT, analyze
from .study import ARMS, prompt
from .sweep import restore

LABELS = ["Full names", "Adaptive aliases", "Grouped rows"]


def render():
    data = analyze((OUT / "trials.jsonl").read_text())
    if json.loads(json.dumps(data)) != json.loads((OUT / "summary.json").read_text()):
        raise ValueError("summary drift")
    for task in data["tasks"].values():
        for arm in ARMS:
            if restore(prompt(task, arm)) != (task["targets"], task["rows"]):
                raise ValueError("packet drift")
    sweep = json.loads((OUT / "sweep.json").read_text())
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?", "When should an agent abbreviate?"
        )
    )
    rows = []
    for label, arm in zip(LABELS, ARMS, strict=True):
        r = data["totals"][arm]
        pct = r["tokens"] * 100 / max(t["tokens"] for t in data["totals"].values())
        cls = "row feature" if arm == data["preferred"] else "row"
        rows.append(
            f"""<div class="{cls}"><span>{label}</span><div class="rail"><div class="bar" style="width:{pct}%"></div></div><span>{r["tokens"]:,}</span><span>{r["passed"]}/16</span></div>"""
        )
    gain = 100 * (1 - sweep["totals"]["selected"][0] / sweep["totals"]["plain"][0])
    card = (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; PYTHON &nbsp; / &nbsp; 11</small></header>
<h1>When is a shorter<br><em>name worth it?</em></h1>
<p>We asked Luna and Terra to find calls in four Python packages. We counted every token, including the alias key.</p>
</div>
<div class="method">
<div class="tag">48 live audits</div>
<p>Half the reports used each function name once. The others repeated names up to 12 times. Grouped rows list each name once above its calls.</p>
</div>
<div class="chart">
<div class="row labels"><span>16 runs per path</span><span>Input + output</span><span>Tokens</span><span>Exact</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>{sweep["rows"]:,}</strong>calls in a wider scan</div>
<div><strong>{sweep["choices"]["plain"]}/{sweep["batches"]}</strong>batches left alone</div>
<div><strong>{gain:.1f}%</strong>fewer prompt tokens</div>
</div>
<p class="note">The wider scan kept calls in file order and chose a format per batch. Its savings use the o200k tokenizer. The live audits above deliberately favor repeated names. Neither measures a full coding session.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Study 11 &nbsp; / &nbsp; Identifier reuse</span></footer>
</main></html>
"""
    )
    (OUT / "card.html").write_text(card)
    template = Path(__file__).with_name("explorer.html").read_text()
    payload = dict(
        labels=LABELS,
        groups={"All audits": data["totals"], **data["buckets"], **data["models"]},
        tasks=data["tasks"],
        sweep=sweep["totals"],
    )
    page = template.replace("__DATA__", json.dumps(payload).replace("<", r"\u003c"))
    (OUT / "index.html").write_text(
        page.replace("__D3__", Path("bench/vendor/d3.min.js").read_text())
    )


if __name__ == "__main__":
    render()
