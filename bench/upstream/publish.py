"""Render the local interactive report and a single-page printable research card."""

import json
from pathlib import Path

from ..stats import saving
from .__main__ import records
from .catalog import OUT, read
from .study import PINS

PUBLIC = "https://github.com/dmoliveira/glyphwire/tree/research/upstream-repairs/results/upstream"


def card(pool, audit):
    tbl = pool["totals"]
    base, short = tbl["whole"], tbl["body"]
    saved = saving(base["tokens"], short["tokens"])
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?",
            "The same score hid two different mistakes",
        )
    )
    bars = []
    for key, title in (("whole", "Full function"), ("body", "Prose removed")):
        r = tbl[key]
        css = "row feature" if key == "body" else "row"
        bars.append(
            f'<div class="{css}"><span>{title}</span><div class="rail"><div class="bar" style="width:{100 * r["tokens"] / base["tokens"]:.2f}%"></div></div><span>{r["tokens"]:,}</span><span>{r["passed"]}/{r["n"]}</span></div>'
        )
    switches = audit["transitions"]
    return (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; PYTHON REPAIRS &nbsp; / &nbsp; 19</small></header>
<h1>Same score.<br><em>Different bugs.</em></h1>
<p>We removed docstrings, blank lines and standalone comments from the model’s view. Could it fix the same ten real Python bugs?</p>
</div>
<div class="method">
<div class="tag">10 bugs × 2 models × 2 run orders</div>
<p>GPT-6 Luna and GPT-6.1 Terra each got the affected function and failing examples. Both versions ended with one patch. We graded each patch with the projects’ own tests.</p>
</div>
<div class="chart">
<div class="row labels"><span>Model input</span><span>Input + output</span><span>Tokens</span><span>Passed</span></div>
{"".join(bars)}
</div>
<div class="numbers">
<div><strong>{saved:.1f}%</strong>fewer total tokens</div>
<div><strong>{switches["pass-fail"]}</strong>passing fix lost</div>
<div><strong>{switches["fail-pass"]}</strong>failed fix recovered</div>
</div>
<p class="note">The shorter prompt fixed an iterator but broke number formatting. We saw no reliable speedup. We chose this variant after the first run and repeated the same bugs in reverse order. The full study includes two other prompt formats.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Study 19 &nbsp; / &nbsp; Five public projects</span></footer>
</main></html>
"""
    )


def assets():
    pool = read("replication")["combined"]
    audit = read("audit")
    data = dict(
        tasks={
            k: dict(
                name=p["symbol"],
                repo=p["repo"].split("/")[-1],
                url=f"https://github.com/{p['repo']}/commit/{p['fix']}",
            )
            for k, p in PINS.items()
        },
        intervals=pool["intervals"],
        rows=[],
    )
    for repeat in (False, True):
        for item in records(repeat):
            r = item.pop("row")
            item.pop("examples")
            data["rows"].append(
                dict(
                    item,
                    **{
                        k: r[k]
                        for k in (
                            "task",
                            "model",
                            "arm",
                            "passed",
                            "tokens",
                            "input",
                            "output",
                            "generation",
                            "validation",
                            "seconds",
                            "assertions",
                            "changed",
                            "ast",
                        )
                    },
                    block=int(repeat) + 1,
                )
            )
    template = Path(__file__).with_name("explorer.html").read_text()
    page = template.replace("__PUBLIC__", PUBLIC).replace(
        "__D3__", Path("bench/vendor/d3.min.js").read_text()
    )
    return {
        "index.html": page.replace(
            "__DATA__", json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
        ),
        "card.html": card(pool, audit),
    }


if __name__ == "__main__":
    for name, text in assets().items():
        (OUT / name).write_text(text)
