"""Build the study card and offline interactive report from audited data."""

import json
from pathlib import Path

from .study import OUT


def render():
    data = json.loads((OUT / "summary.json").read_text())
    data["control"] = json.loads((OUT / "control.json").read_text())
    data["followup"] = json.loads((OUT / "followup.json").read_text())
    data["agreement"] = json.loads((OUT / "agreement.json").read_text())
    totals = data["totals"]
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?",
            "Which answers need a second opinion?",
        )
    )
    rows = []
    for key in ("single", "selective", "full"):
        r = totals[key]
        pct = r["tokens"] * 100 / max(v["tokens"] for v in totals.values())
        css = "row feature" if key == "selective" else "row"
        rows.append(
            f"""<div class="{css}"><span>{key.title()}</span><div class="rail"><div class="bar" style="width:{pct}%"></div></div><span>{r["tokens"]:,}</span><span>{r["wrong"]}</span></div>"""
        )
    a, b, c = [totals[k] for k in ("single", "selective", "full")]
    card = (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; PYTHON &nbsp; / &nbsp; 15</small></header>
<h1>Which answers need<br><em>a second opinion?</em></h1>
<p>We hid a keyword at 97 Python call sites. Luna and Terra each tried to recover it. Could we check fewer answers and still catch mistakes?</p>
</div>
<div class="method">
<div class="tag">194 predictions across two models</div>
<p>Selective verification trusts a matching variable or attribute name. A second model checks other predictions. Disagreements go to review.</p>
</div>
<div class="chart">
<div class="row labels"><span>Policy</span><span>Input + output</span><span>Tokens</span><span>Wrong</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>{data["comparisons"]["full"]["saved"]["tokens"]:.1f}%</strong>saved vs full</div>
<div><strong>{b["caught"]}/{a["wrong"]}</strong>errors caught</div>
<div><strong>{b["lost"]}</strong>correct sent to review</div>
</div>
<p class="note">Single, selective and full kept {a["correct"]}, {b["correct"]} and {c["correct"]} correct answers respectively. Selective used {100 * (b["tokens"] / a["tokens"] - 1):.1f}% more tokens than single. These estimates reuse measured calls and exclude human review.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Study 15 &nbsp; / &nbsp; Selective verification</span></footer>
</main></html>
"""
    )
    (OUT / "card.html").write_text(card)
    template = Path(__file__).with_name("explorer.html").read_text()
    page = template.replace("__DATA__", json.dumps(data).replace("<", r"\u003c"))
    (OUT / "index.html").write_text(
        page.replace("__D3__", Path("bench/vendor/d3.min.js").read_text())
    )


if __name__ == "__main__":
    render()
