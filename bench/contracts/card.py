"""Create a social card showing the imported-declaration comparison."""

from pathlib import Path

from glyphwire._json import load


def card(report):
    group = report["groups"]["external"]
    totals = group["totals"]
    max_tokens = max(v["tokens"] for v in totals.values())
    rows = []
    for key, label in (("paths", "Path only"), ("auto", "Path + declaration")):
        values = totals[key]
        pct = 100 * values["tokens"] / max_tokens
        cls = "row feature" if key == "auto" else "row"
        rows.append(
            f"""<div class="{cls}"><span>{label}</span><div class="rail"><div class="bar" style="width:{pct:.3f}%"></div></div><span>{values["tokens"]:,}</span><span>{values["first_correct"]}/16</span></div>"""
        )
    tokens = group["saved"]["tokens"]
    seconds = group["saved"]["seconds"]
    passed = sum(a["passed"] for a in totals.values())
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?", "Should an error show the API?"
        )
    )
    return (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; PYTHON + TYPESCRIPT &nbsp; 04</small></header>
<h1>One failing test.<br><em>One extra line of context.</em></h1>
<p>Both agents tried passing Python arguments by position. The helper required keywords. What if the test tool showed the function signature with the error?</p>
</div>
<div class="method">
<div class="tag">The experiment</div>
<p>GPT-6 Luna and GPT-6.1 Terra each repaired eight expressions twice. Both formats included the failure and file path. One added the imported Python signature or TypeScript interface.</p>
</div>
<div class="chart">
<div class="row labels"><span>16 runs per format</span><span>Total model tokens</span><span>Tokens</span><span>1st pass</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>{abs(tokens):.1f}%</strong>{"fewer" if tokens > 0 else "more"} total tokens</div>
<div><strong>{abs(seconds):.1f}%</strong>{"less" if seconds > 0 else "more"} elapsed time</div>
<div><strong>{passed}/32</strong>final repairs passed</div>
</div>
<p class="note">Model requests went from {totals["paths"]["turns"]} to {totals["auto"]["turns"]}. Tokens include cache reads. These results cover eight synthetic tasks with imports. In 16 additional control runs, the tool skipped the hint because the declaration was already in the file.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>8 issues &nbsp;×&nbsp; 2 models &nbsp;×&nbsp; 2 formats</span></footer>
</main></html>
"""
    )


if __name__ == "__main__":
    folder = Path("results/contracts")
    (folder / "card.html").write_text(card(load((folder / "summary.json").read_text())))
