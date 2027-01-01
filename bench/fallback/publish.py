"""Build Study 20 from verified measurements and bundled D3 components."""

import json
from collections import defaultdict
from pathlib import Path

from .__main__ import records
from .cases import OUT, TASKS, read
from .protocol import PINS, VIEWS, question
from .tables import make

PUBLIC = "https://github.com/dmoliveira/glyphwire/tree/research/live-fallback/results/fallback"


def card(report):
    t = report["totals"]
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?",
            "Can one retry protect a shorter prompt?",
        )
    )
    bars = []
    for k, title in (("full", "Full first"), ("short", "Short first")):
        r = t[k]
        css = "row feature" if k == "short" else "row"
        width = 100 * r["tokens"] / max(t[v]["tokens"] for v in VIEWS)
        bars.append(
            f'<div class="{css}"><span>{title}</span><div class="rail"><div class="bar" style="width:{width:.3f}%"></div></div><span>{r["tokens"]:,}</span><span>{r["passed"]}/{r["n"]}</span></div>'
        )
    short = t["short"]
    total = short["retries"] + t["full"]["retries"]
    recovered = short["rescued"] + t["full"]["rescued"]
    return (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; LIVE RETRIES &nbsp; / &nbsp; 20</small></header>
<h1>Can one retry protect<br><em>a shorter prompt?</em></h1>
<p>GPT-6 Luna and GPT-6.1 Terra tried two ways to fix real Python bugs across six projects. We counted every failed attempt.</p>
</div>
<div class="method">
<div class="tag">12 bugs × 2 models × 2 run orders</div>
<p>The short view removed comments, blank lines and docstrings. When a local check failed, the host switched views for one fresh attempt. Separate tests graded the result.</p>
</div>
<div class="chart">
<div class="row labels"><span>First prompt</span><span>Input + output</span><span>Tokens</span><span>Passed</span></div>
{"".join(bars)}
</div>
<div class="numbers">
<div><strong>{t["saved"]["tokens"]:.1f}%</strong>fewer total tokens</div>
<div><strong>{total}</strong>live retries</div>
<div><strong>{recovered}</strong>repairs recovered</div>
</div>
<p class="note">Starting short saved tokens but lost {len(t["losses"])} passing repairs. One loss came from identical inputs. The other patch passed the host checks and broke a hidden test. We found no reliable speedup.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Study 20 &nbsp; / &nbsp; Conditional retries</span></footer>
</main></html>
"""
    )


def assets():
    report = read("summary")
    audit = read("audit")
    refs = read("preflight")
    detail = defaultdict(list)
    for row in records():
        detail[row["job"]].append(row)
    data = dict(
        tasks={
            k: dict(
                name=t["symbol"],
                repo=PINS[k]["slug"].split("/")[-1],
                url=f"https://github.com/{PINS[k]['slug']}/commit/{PINS[k]['fix']}",
                prompts={v: question(k, v, refs[k]) for v in VIEWS},
            )
            for k, t in TASKS.items()
        },
        rows=report["rows"],
        details=detail,
        intervals=report["intervals"],
        shared=report["shared_intervals"],
        feedback=audit["feedback"]["totals"],
        normalized=audit["normalized"],
        requests=audit["requests"],
    )
    template = Path(__file__).with_name("explorer.html").read_text()
    chrome = Path("bench/upstream/explorer.html").read_text().split("</style>")[0]
    page = chrome.replace("19 · Same score, different bugs", "20 · One retry, two views") + template
    page = page.replace("__FILES__", PUBLIC.replace("/tree/", "/blob/"))
    page = page.replace("__PUBLIC__", PUBLIC).replace(
        "__D3__", Path("bench/vendor/d3.min.js").read_text()
    )
    return {
        "index.html": page.replace(
            "__DATA__", json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
        ),
        "card.html": card(report),
        "TABLES.md": make(report, audit),
    }


if __name__ == "__main__":
    for name, content in assets().items():
        (OUT / name).write_text(content)
