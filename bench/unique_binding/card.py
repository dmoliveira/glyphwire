"""Create a social card showing the tool-first study."""

from pathlib import Path

from glyphwire._json import load


def card(report):
    group = report["groups"]["combined"]
    totals = {k: group[k] for k in ("agent", "gate")}
    max_tokens = max(v["tokens"] for v in totals.values())
    rows = []
    for key, label in (("agent", "Agent only"), ("gate", "Tool first")):
        values = totals[key]
        pct = 100 * values["tokens"] / max_tokens
        cls = "row feature" if key == "gate" else "row"
        rows.append(
            f"""<div class="{cls}"><span>{label}</span><div class="rail"><div class="bar" style="width:{pct:.3f}%"></div></div><span>{values["tokens"]:,}</span><span>{values["first_correct"]}/16</span></div>"""
        )
    tokens = group["savings"]["tokens"]
    seconds = group["savings"]["elapsed"]
    passed = sum(a["passed"] for a in totals.values())
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?",
            "When can Python skip the model?",
        )
    )
    return (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; PYTHON &nbsp; / &nbsp; 08</small></header>
<h1>One valid answer.<br><em>Zero model calls.</em></h1>
<p>When Python can prove only one keyword label fits, can a tool restore it before calling a coding agent?</p>
</div>
<div class="method">
<div class="tag">The experiment</div>
<p>We planted eight keyword errors and paired each repair on Luna and Terra. Half were deliberately solvable locally. Ambiguous cases went to the model.</p>
</div>
<div class="chart">
<div class="row labels"><span>16 runs per path</span><span>Total model tokens</span><span>Tokens</span><span>1st pass</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>{abs(tokens):.1f}%</strong>{"fewer" if tokens > 0 else "more"} total tokens</div>
<div><strong>{abs(seconds):.1f}%</strong>{"less" if seconds > 0 else "more"} elapsed time</div>
<div><strong>{passed}/32</strong>final repairs passed</div>
</div>
<p class="note">The tool handled eight of 16 attempts locally. In a wider scan, only seven of 613 calls with keywords met its strict eligibility rules. These savings describe the selected workload. They cannot predict repository-wide performance.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>8 tasks &nbsp;×&nbsp; 2 models &nbsp;×&nbsp; 2 paths</span></footer>
</main></html>
"""
    )


if __name__ == "__main__":
    folder = Path("results/unique-binding")
    (folder / "card.html").write_text(card(load((folder / "summary.json").read_text())))
