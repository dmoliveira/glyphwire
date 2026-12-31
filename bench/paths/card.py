"""Build the follow-up social card from the verified summary and the first card's styles."""

from pathlib import Path

from glyphwire._json import load


def card(summary):
    totals = summary["totals"]
    saved = summary["percent_saved"]["paths_vs_full"]
    tokens = saved["tokens"]
    timing = saved["seconds"]
    passed = sum(a["passed"] for a in totals.values())
    first_counts = [totals[k]["first_correct"] for k in ("full", "paths", "source")]
    maximum = max(a["tokens"] for a in totals.values())
    labels = {"full": "Full logs", "paths": "Compact + path", "source": "Compact + path + SQL"}
    bars = []
    for arm, name in labels.items():
        group = totals[arm]
        width = 100 * group["tokens"] / maximum
        extra = " feature" if arm == "paths" else ""
        shade = "background:#8b6749" if arm == "source" else ""
        bars.append(
            f"""<div class="row{extra}"><span>{name}</span><div class="rail"><div class="bar" style="width:{width:.3f}%;{shade}"></div></div><span>{group["tokens"]:,}</span><span>{group["seconds"]:.1f}s</span></div>"""
        )
    first = Path("results/agents/card.html").read_text()
    header = first.split("<main>")[0].replace(
        "What should a coding agent see when a test fails?", "Is the file path enough?"
    )
    return (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; SQL REPAIRS &nbsp; 02</small></header>
<h1>When a test fails,<br><em>is the file path enough?</em></h1>
<p>GPT-6 Luna and GPT-6.1 Terra each tackled six new SQL bugs in two projects. We rotated all six possible orders so each format ran first, second and last equally often.</p>
</div>
<div class="method">
<div class="tag">The experiment</div>
<p>We compared full logs with two compact versions. Both kept every failure and named the exact file to open. One also included its SQL. We checked the first edit and the final repair separately.</p>
</div>
<div class="chart">
<div class="row labels"><span>12 runs per format</span><span>Total model tokens</span><span>Tokens</span><span>Time</span></div>
{"".join(bars)}
</div>
<div class="numbers">
<div><strong>{abs(tokens):.1f}%</strong>{"fewer" if tokens > 0 else "more"} total tokens</div>
<div><strong>{abs(timing):.1f}%</strong>{"less" if timing > 0 else "more"} elapsed time</div>
<div><strong>{passed}/36</strong>final repairs passed</div>
</div>
<p class="note">Savings compare path-only context with full logs and include cache reads. First edits passed in {first_counts[0]}/12 runs with full logs, {first_counts[1]}/12 with paths, and {first_counts[2]}/12 with paths and SQL. With six issues, the timing does not establish a reliable speedup.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>6 issues &nbsp;×&nbsp; 2 models &nbsp;×&nbsp; 3 formats</span></footer>
</main></html>
"""
    )


if __name__ == "__main__":
    folder = Path("results/paths")
    (folder / "card.html").write_text(card(load((folder / "summary.json").read_text())))
