"""Create a social card showing the routing study."""

from pathlib import Path

from glyphwire._json import load


def card(report):
    group = report["groups"]["combined"]
    totals = group["totals"]
    max_tokens = max(v["tokens"] for v in totals.values())
    rows = []
    for key, label in (
        ("auto", "Auto for both"),
        ("keys", "Keys for both"),
        ("routed", "By model"),
    ):
        values = totals[key]
        pct = 100 * values["tokens"] / max_tokens
        cls = "row feature" if key == "routed" else "row"
        rows.append(
            f"""<div class="{cls}"><span>{label}</span><div class="rail"><div class="bar" style="width:{pct:.3f}%"></div></div><span>{values["tokens"]:,}</span><span>{values["first_correct"]}/16</span></div>"""
        )

    def delta(arm):
        value = group["vs"][arm]["saved"]["tokens"]
        return f"{-value:+.1f}%"

    passed = totals["auto"]["passed"] + totals["keys"]["passed"]
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?",
            "Which context fits each model?",
        )
    )
    return (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; FOUR PACKAGES &nbsp; 07</small></header>
<h1>Same Python bug.<br><em>Different context?</em></h1>
<p>Should both models see the same evidence when a Python call fails? We picked a rule before testing four new packages.</p>
</div>
<div class="method">
<div class="tag">The experiment</div>
<p>Give Luna the signature and a wider read (Auto). Give Terra the exact call and keyword names (Keys). Test both formats twice on each model, then score the preselected runs.</p>
</div>
<div class="chart">
<div class="row labels"><span>16 runs per row</span><span>Total model tokens</span><span>Tokens</span><span>1st pass</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>{delta("auto")}</strong>tokens vs Auto</div>
<div><strong>{delta("keys")}</strong>tokens vs Keys</div>
<div><strong>{passed}/32</strong>final repairs passed</div>
</div>
<p class="note">The third row reuses 16 of the 32 sessions above. Token totals include cache reads. We removed keyword labels from one call each in pytest, Typer, Pydantic and Hugging Face Hub.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>4 tasks &nbsp;×&nbsp; 2 models &nbsp;×&nbsp; 2 rounds</span></footer>
</main></html>
"""
    )


if __name__ == "__main__":
    folder = Path("results/dispatch")
    (folder / "card.html").write_text(card(load((folder / "summary.json").read_text())))
