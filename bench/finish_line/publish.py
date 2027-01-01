"""Build an offline explorer and a LinkedIn-sized share card from archived measurements."""

import json
from pathlib import Path

from .cases import BUGS, TASKS, source
from .study import OUT, PUBLIC


def read(name):
    return json.loads((OUT / (name + ".json")).read_text())


def card(pool, primary, repeat):
    base = pool["totals"]["rows"]
    candidate = pool["totals"]["both"]
    saved = pool["comparisons"]["rows-both"]["saved"]
    header = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?", "Who should finish the repair?"
        )
    )
    rows = []
    for key, title in (("rows", "Model confirms"), ("both", "Host verifies")):
        r = pool["totals"][key]
        css = "row feature" if key == "both" else "row"
        rows.append(
            f'<div class="{css}"><span>{title}</span><div class="rail"><div class="bar" style="width:{100 * r["tokens"] / base["tokens"]}%"></div></div><span>{r["tokens"]:,}</span><span>{r["passed"]}/{r["n"]}</span></div>'
        )
    first, second = (d["comparisons"]["rows-both"]["saved"]["seconds"] for d in (primary, repeat))
    return (
        header
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; CODE REPAIR &nbsp; / &nbsp; 18</small></header>
<h1>What if the patch was<br><em>the last reply?</em></h1>
<p>We asked GPT-6 Luna and GPT-6.1 Terra to repair Python functions. Could we skip the model’s last “PASS” and keep every test?</p>
</div>
<div class="method">
<div class="tag">8 issues × 2 models × 2 run orders</div>
<p>We grouped repeated failures. The model read the code and returned a patch. The host applied it in memory, ran the checks and decided whether to retry.</p>
</div>
<div class="chart">
<div class="row labels"><span>Workflow</span><span>Input + output</span><span>Tokens</span><span>Passed</span></div>
{"".join(rows)}
</div>
<div class="numbers">
<div><strong>{saved["tokens"]:.1f}%</strong>fewer total tokens</div>
<div><strong>{saved["uncached"]:.1f}%</strong>less uncached input</div>
<div><strong>{saved["seconds"]:.1f}%</strong>less elapsed time</div>
</div>
<p class="note">{base["turns"]} → {candidate["turns"]} model requests. Time fell {first:.1f}% on the first run and {second:.1f}% in reverse order. These were seeded, function-level repairs with bounded edits. Broader coding work remains untested.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Study 18 &nbsp; / &nbsp; Verified repairs</span></footer>
</main></html>
"""
    )


def assets():
    primary = read("summary")
    repeat = read("repeat")
    pooled = read("combined")["pooled"]
    data = {
        label: dict(totals=d["totals"], models=d["models"], ci=d["sensitivity"]["time"]["ci"])
        for label, d in (("primary", primary), ("repeat", repeat), ("pooled", pooled))
    }
    data["source"] = PUBLIC
    data["cases"] = {task: [BUGS[name][4] for name in names] for task, names in TASKS.items()}
    data["rows"] = []
    for r in primary["rows"] + repeat["rows"]:
        if r["arm"] not in ("rows", "both"):
            continue
        lines = {}
        for name, num, old, new in r["edits"]:
            fixture = source(name)
            lines[name] = (
                fixture.choices[num, old, new][1].splitlines()[num - fixture.start].strip()
            )
        data["rows"].append(
            {
                k: r[k]
                for k in (
                    "arm",
                    "task",
                    "model",
                    "rep",
                    "seconds",
                    "turns",
                    "tokens",
                    "uncached",
                    "output",
                    "edits",
                    "passed",
                    "exact",
                    "retried",
                )
            }
            | dict(lines=lines)
        )
    template = Path(__file__).with_name("explorer.html").read_text()
    page = template.replace(
        "__DATA__", json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    )
    return {
        "index.html": page.replace("__D3__", Path("bench/vendor/d3.min.js").read_text()),
        "card.html": card(pooled, primary, repeat),
    }


if __name__ == "__main__":
    for filename, body in assets().items():
        (OUT / filename).write_text(body)
