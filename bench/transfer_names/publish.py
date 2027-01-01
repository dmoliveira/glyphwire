"""Offline report and card for the frozen name-matching replication."""

import json
from pathlib import Path

from .prepare import OUT


def render():
    data = json.loads((OUT / "summary.json").read_text())
    data["codec"] = json.loads((OUT / "codec.json").read_text())
    template = Path(__file__).with_name("explorer.html").read_text()
    page = template.replace("__DATA__", json.dumps(data).replace("<", r"\u003c"))
    (OUT / "index.html").write_text(
        page.replace("__D3__", Path("bench/vendor/d3.min.js").read_text())
    )
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?",
            "Can a variable name replace a model call?",
        )
    )
    group = data["groups"]["agreement"]
    a, b = group["totals"].values()
    rows = []
    for name, r in (("Full agreement", a), ("Names first", b)):
        rows.append(
            f"""<div class="row {"feature" if r is b else ""}"><span>{name}</span><div class="rail"><div class="bar" style="width:{100 * r["tokens"] / max(a["tokens"], b["tokens"])}%"></div></div><span>{r["tokens"]:,}</span><span>{r["correct"]}/46</span></div>"""
        )
    card = (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; PYTHON &nbsp; / &nbsp; 16</small></header>
<h1>Fewer tokens.<br><em>One more call to review.</em></h1>
<p>We hid keywords in 46 Python calls from Black, Django, NetworkX and Rich. Could local name matching safely reduce model input?</p>
</div>
<div class="method">
<div class="tag">Fresh cases · Luna and Terra</div>
<p>All 26 local matches were correct. On the smaller batch, Luna declined a NetworkX answer it had previously got right. Terra kept it.</p>
</div>
<div class="chart">
<div class="row labels"><span>Policy</span><span>Input + output</span><span>Tokens</span><span>Correct</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>{group["comparison"]["saved"]["tokens"]:.1f}%</strong>fewer tokens</div>
<div><strong>{a["review"]} → {b["review"]}</strong>sent to review</div>
<div><strong>{a["wrong"]} → {b["wrong"]}</strong>wrong answers</div>
</div>
<p class="note">Both policies needed 10 requests. In a separate stress test, two valid originals produced identical masked evidence. Both models chose the same label, so one original in every pair was missed.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Study 16 &nbsp; / &nbsp; Name matching</span></footer>
</main></html>
"""
    )
    (OUT / "card.html").write_text(card)


if __name__ == "__main__":
    render()
