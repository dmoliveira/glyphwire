"""Publish a self-contained D3 notebook and a 4:5 social card."""

import json
from pathlib import Path

from glyphwire._json import load

from . import references
from .data import OUT


def read(name):
    return json.loads((OUT / (name + ".json")).read_text())


def examples():
    result = {}
    lines = (OUT / "references.jsonl").read_text().splitlines()
    for (p, page), line in zip(references.schedule(), lines, strict=True):
        r = load(line)
        if not p.items() <= r.items():
            raise ValueError("order")
        task = result.setdefault(
            page.key,
            dict(repo=page.repo, question=references.RULES[p["target"]][0], views={}, replies={}),
        )
        task["views"][p["arm"]] = references.provide(page, p["arm"])[0]
        task["replies"].setdefault(p["model"], {})[p["arm"]] = dict(
            reply=r["reply"],
            answer=r["answer"],
            correct=r["calls"] == 1 and r["answer"] == references.oracle(page, p["target"]),
            tokens=sum(n for n, _ in r["steps"]) + r["output"],
        )
    return result


def card():
    stats = read("output")
    totals = stats["totals"]
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?", "Are letters cheaper than words?"
        )
    )
    rows = []
    for arm, name in [
        ("rows", "Row numbers"),
        ("letters", "Letter keys"),
        ("words", "Group names"),
    ]:
        r = totals[arm]
        pct = 100 * r["tokens"] / max(x["tokens"] for x in totals.values())
        css = "row feature" if arm == "words" else "row"
        rows.append(
            f"""<div class="{css}"><span>{name}</span><div class="rail"><div class="bar" style="width:{pct}%"></div></div><span>{r["tokens"]:,}</span><span>{r["passed"]}/{r["n"]}</span></div>"""
        )
    savings = stats["comparisons"]["rows-words"]["saved"]["tokens"]
    return (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; CI TOOLS &nbsp; / &nbsp; 17</small></header>
<h1>The shortest reply<br><em>cost more overall.</em></h1>
<p>We asked Luna and Terra to select groups of CI jobs. What if the models could name a group instead of copying every job number?</p>
</div>
<div class="method">
<div class="tag">12 snapshots × 2 models × 3 formats</div>
<p>For group names and letters the tool kept job numbers locally. After each reply, the host expanded the selected groups to the original rows.</p>
</div>
<div class="chart">
<div class="row labels"><span>Reply format</span><span>Input + output</span><span>Tokens</span><span>Exact</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>{savings:.1f}%</strong>saved vs row lists</div>
<div><strong>72/72</strong>exact answers</div>
<div><strong>0</strong>extra model turns</div>
</div>
<p class="note">Letter replies took one visible token each. Including the keys and all model usage, names cost 124 fewer tokens than letters. No reliable speedup on this sample.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Study 17 &nbsp; / &nbsp; Shared vocabulary</span></footer>
</main></html>
"""
    )


def handoff_card():
    stats = read("chain")["combined"]
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?", "What should two agents exchange?"
        )
    )
    rows = []
    for arm, name in [("rows", "Per-job list"), ("words", "Group counts")]:
        r = stats["totals"][arm]
        pct = 100 * r["tokens"] / stats["totals"]["rows"]["tokens"]
        css = "row feature" if arm == "words" else "row"
        rows.append(
            f"""<div class="{css}"><span>{name}</span><div class="rail"><div class="bar" style="width:{pct}%"></div></div><span>{r["tokens"]:,}</span><span>{r["passed"]}/{r["n"]}</span></div>"""
        )
    return (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; TWO AGENTS &nbsp; / &nbsp; 17</small></header>
<h1>31 successes.<br><em>One agent counted 30.</em></h1>
<p>What should a second coding agent receive when it needs totals and priorities? We tested a list of job outcomes against counts by status.</p>
</div>
<div class="method">
<div class="tag">12 CI snapshots × 2 directions × 2 formats</div>
<p>Luna and Terra traded roles. The host checked each recorded selection. A fresh receiver reported the total, non-success count and highest priority.</p>
</div>
<div class="chart">
<div class="row labels"><span>Handoff</span><span>Both stages</span><span>Tokens</span><span>Exact</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>14.0%</strong>fewer model tokens</div>
<div><strong>2,235</strong>tokens saved</div>
<div><strong>0</strong>extra model turns</div>
</div>
<p class="note">All 23 baseline successes held. One count improved in this sample. The timing result was inconclusive. Counts cannot answer questions about individual job identity or order.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Study 17 &nbsp; / &nbsp; Agent handoffs</span></footer>
</main></html>
"""
    )


def render():
    data = {k: read(k) for k in ("summary", "output", "validation", "guard", "checks", "transfer")}
    data["transfer"].pop("records")
    for k in ("summary", "output", "validation"):
        for c in data[k]["comparisons"].values():
            del c["efficiency"]
    data["chain"] = read("chain")
    for k in ("combined", "recipient"):
        del data["chain"][k]["comparison"]["efficiency"]
    data["examples"] = examples()
    data["breakdown"] = read("breakdown")["totals"]
    wire = read("transport")
    data["wire"] = {k: wire[k] for k in ("ci", "keyword")}
    template = Path(__file__).with_name("explorer.html").read_text()
    page = template.replace("__DATA__", json.dumps(data).replace("<", r"\u003c"))
    (OUT / "index.html").write_text(
        page.replace("__D3__", Path("bench/vendor/d3.min.js").read_text())
    )
    (OUT / "card.html").write_text(card())
    (OUT / "handoff.html").write_text(handoff_card())


if __name__ == "__main__":
    render()
