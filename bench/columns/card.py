"""Render the third field note from the recorded measurements."""

from pathlib import Path

from glyphwire._json import load


def card(summary):
    totals = summary["totals"]
    saved = summary["percent_saved"]["columns_vs_paths"]
    tokens = saved["tokens"]
    timing = saved["seconds"]
    passed = sum(a["passed"] for a in totals.values())
    maximum = max(a["tokens"] for a in totals.values())
    labels = {"paths": "Path only", "columns": "Path + names"}
    bars = []
    for arm, name in labels.items():
        group = totals[arm]
        width = 100 * group["tokens"] / maximum
        extra = " feature" if arm == "columns" else ""
        bars.append(
            f"""<div class="row{extra}"><span>{name}</span><div class="rail"><div class="bar" style="width:{width:.3f}%"></div></div><span>{group["tokens"]:,}</span><span>{group["first_correct"]}/16</span></div>"""
        )
    first = Path("results/agents/card.html").read_text()
    header = first.split("<main>")[0].replace(
        "What should a coding agent see when a test fails?",
        "Can six column names prevent a wrong edit?",
    )
    return (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; SQL REPAIRS &nbsp; 03</small></header>
<h1>Can six column names<br><em>prevent a wrong edit?</em></h1>
<p>In our previous study, all four failed first edits guessed a column name. We gave GPT-6 Luna and GPT-6.1 Terra eight new SQL bugs and tested a small change to the test log.</p>
</div>
<div class="method">
<div class="tag">The experiment</div>
<p>Both versions showed every failure and the exact file path. One also listed all six column names from the live test table. Those names added just 25–26 tokens to the initial log on o200k_base.</p>
</div>
<div class="chart">
<div class="row labels"><span>16 runs per format</span><span>Total model tokens</span><span>Tokens</span><span>1st pass</span></div>
{"".join(bars)}
</div>
<div class="numbers">
<div><strong>{abs(tokens):.1f}%</strong>{"fewer" if tokens > 0 else "more"} total tokens</div>
<div><strong>{abs(timing):.1f}%</strong>{"less" if timing > 0 else "more"} elapsed time</div>
<div><strong>{passed}/32</strong>final repairs passed</div>
</div>
<p class="note">Compared with paths alone, first edits with unknown columns went from {totals["paths"]["unknown_column"]} to {totals["columns"]["unknown_column"]}. Total tokens include cache reads. We rotated the order and checked each edit on withheld tests. Timing is exploratory across two synthetic projects.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>8 issues &nbsp;×&nbsp; 2 models &nbsp;×&nbsp; 2 formats</span></footer>
</main></html>
"""
    )


if __name__ == "__main__":
    folder = Path("results/columns")
    (folder / "card.html").write_text(card(load((folder / "summary.json").read_text())))
