"""Offline explorer, printable research card, complete results and reproducible ZIP."""

import difflib
import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from ..checked_edits.trial import records, require
from .cases import CASES, OUT, PROJECTS, fixture, read
from .study import ARMS, GUIDE, SYSTEM, patch, request
from .upstream import FILES

PUBLIC = "https://github.com/dmoliveira/glyphwire/tree/research/checked-workflow/results/workflow22"


def explorer(d):
    trace = {}
    prev = None
    for r, g in zip(records(OUT / "live.jsonl"), records(OUT / "grades.jsonl"), strict=True):
        prompt, text = request(r, prev if r["attempt"] == 2 else None)
        diff = "No permitted patch"
        if r["patch"]:
            before = fixture(r["key"])[1]
            after = patch(r, r["reply"])
            diff = "\n".join(
                difflib.unified_diff(
                    before.splitlines(), after.splitlines(), "before", "proposal", lineterm=""
                )
            )
        full = "\n\n".join(
            [SYSTEM, GUIDE, prompt, "read_source()", text if r["calls"] else "(not requested)"]
        )
        result = (
            "Live · "
            + (r["error"] or "4/4 passed")
            + "    Reserved · "
            + (g["error"] or "6/6 passed")
        )
        trace.setdefault(r["job"], []).append(
            dict(prompt=full, reply=r["reply"], diff=diff, result=result)
        )
        prev = r
    data = d | dict(trace=trace, tasks={k: c[4] for k, c in CASES.items()})
    data["prefetch"] = read("inline")["rows"]
    data["inline"] = {r["job"]: r["reply"] for r in records(OUT / "inline.jsonl")}
    data["upstream"] = read("upstream-summary")
    html = Path(__file__).with_name("explorer.html").read_text()
    return html.replace("__D3__", Path("bench/vendor/d3.min.js").read_text()).replace(
        "__DATA__", json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    )


def card(d):
    head = (
        Path("results/agents/card.html")
        .read_text()
        .split("<main>")[0]
        .replace(
            "What should a coding agent see when a test fails?",
            "What should a source tool send back?",
        )
    )
    t = d["totals"]
    z = d["comparisons"]["full_combined"]
    a = z["saved"]["tokens"]
    largest = max(r["tokens"] for r in t.values())
    bars = []
    for k, label in zip(ARMS, ["Full module", "Trim only", "Trim + example"], strict=True):
        r = t[k]
        css = "row feature" if k == "combined" else "row"
        bars.append(
            f"""<div class="{css}"><span>{label}</span><div class="rail"><div class="bar" style="width:{r["tokens"] / largest:.4%}"></div></div><span>{r["tokens"]:,}</span><span>{r["passed"]}/16</span></div>"""
        )
    bounds = z["ci"]["tokens"]
    return (
        head
        + f"""<main>
<div class="hero">
<header><div><b>gw</b>Glyphwire</div><small>FIELD NOTES &nbsp; / &nbsp; SOURCE TOOLS &nbsp; / &nbsp; 22</small></header>
<h1>What should a source<br><em>tool send back?</em></h1>
<p>GPT-6 Luna and GPT-6.1 Terra each requested a Python module, read the source and returned a patch. We counted both turns and every retry.</p>
</div>
<div class="method"><div class="tag">8 seeded bugs × 2 models × 3 workflows</div>
<p>We kept line numbers and removed blank lines, comments and docstrings. Then we tried spending some of those tokens on a second example.</p></div>
<div class="chart"><div class="row labels"><span>Tool response</span><span>Input + output</span><span>Tokens</span><span>Passed</span></div>
{"".join(bars)}</div>
<div class="numbers"><div><strong>{abs(a):.1f}%</strong>{"fewer" if a >= 0 else "more"} total tokens</div><div><strong>{z["smaller"]}/16</strong>lower token count</div><div><strong>{z["faster"]}/16</strong>faster jobs</div></div>
<p class="note">Trim + example vs full. Token savings ranged from {bounds[0]:.1f}% to {bounds[1]:.1f}% in the 95% bootstrap interval. Four projects, known files and a busy host limit generalization.</p>
<footer><span>github.com/dmoliveira/glyphwire</span><span>Study 22 &nbsp; / &nbsp; Source tools</span></footer>
</main></html>
"""
    )


def tables(d, p):
    lines = [
        "# Study 22 · All recorded outcomes",
        "",
        "## From first prompt through live verification",
        "",
        "Input includes cache reads. After read includes the repeated context. Time includes retries. Accuracy also requires independent checks. Exact means the final edit restored all original source bytes.",
        "",
        "| Model | Arm | Pass | Exact | False accepts | Retries | Turns | Reads | Before read | After read | Cached | Output | Total tokens | Seconds |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, t in ({"Both": d["totals"]} | d["models"]).items():
        for arm, r in t.items():
            fields = [
                "exact",
                "escapes",
                "retries",
                "turns",
                "tool_calls",
                "first_input",
                "after_read",
                "cached_prompt_tokens",
                "completion_tokens",
                "tokens",
            ]
            lines.append(
                f"| {name} | {arm} | {r['passed']}/{r['n']} | "
                + " | ".join(f"{r[k]:,}" for k in fields)
                + f" | {r['elapsed_seconds']:.2f} |"
            )
    lines += [
        "",
        "## Matched comparisons",
        "",
        "Positive percentages favor the second arm. Brackets show the 95% project bootstrap interval. The last columns list job IDs in the second arm. Extra turns are flagged at equal or better accuracy.",
        "",
        "| Pair | Tokens saved | Time saved | Smaller | Faster | Lost | Gained | Extra turns |",
        "|---|---:|---:|---:|---:|---|---|---|",
    ]

    def pct(c, k):
        a, b = c["ci"][k]
        return f"{c['saved'][k]:.1f}% [{a:.1f}, {b:.1f}]"

    for name, c in d["comparisons"].items():
        flags = [", ".join(map(str, c[k])) or "—" for k in ("lost", "gained", "extra")]
        lines.append(
            f"| {name.replace('_', ' → ')} | {pct(c, 'tokens')} | {pct(c, 'elapsed_seconds')} | {c['smaller']}/16 | {c['faster']}/16 | "
            + " | ".join(flags)
            + " |"
        )
    lines += [
        "",
        "## Time in seconds",
        "",
        "The first two phases are totals. Percentiles describe total time per job. At this size p95 and p99 are both the maximum.",
        "",
        "| Arm | Through reply | Live checker | p50 | p95 | p99 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for k, r in d["totals"].items():
        lines.append(
            "| "
            + k
            + " | "
            + " | ".join(f"{r[x]:.2f}" for x in ("generation", "gate", "p50", "p95", "p99"))
            + " |"
        )
    lines += [
        "",
        "## Follow-up with the source supplied directly",
        "",
        "First attempts only, with response time from the Codex client. These later calls are separate from the main experiment. Each row covers the same 16 bug and model pairs. The inline path reuses reference outputs only for identical source bytes.",
        "",
        "| Path | Pass | Exact | Turns | Tool calls | Input | Cached | Output | Tokens | Response seconds |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for k, r in p["totals"].items():
        lines.append(
            f"| {k} | {r['passed']}/16 | "
            + " | ".join(
                f"{r[x]:,}"
                for x in (
                    "exact",
                    "turns",
                    "tool_calls",
                    "prompt_tokens",
                    "cached_prompt_tokens",
                    "completion_tokens",
                    "tokens",
                )
            )
            + f" | {r['elapsed_seconds']:.2f} |"
        )
    lines += [
        "",
        "## Primary jobs",
        "",
        "| ID | Defect | Model | Format | Pass | Exact | Tokens | Turns | Seconds |",
        "|---:|---|---|---|---|---|---:|---:|---:|",
    ]
    for r in d["rows"]:
        lines.append(
            "| "
            + " | ".join(
                str(r[k])
                for k in ("job", "key", "model", "arm", "passed", "exact", "tokens", "turns")
            )
            + f" | {r['elapsed_seconds']:.2f} |"
        )
    lines += [
        "",
        "[Summary and sensitivity](summary.json) · [Inline analysis](inline.json) · [Live calls](live.jsonl) · [Independent grades](grades.jsonl) · [Inline calls](inline.jsonl) · [Inline grades](inline-grades.jsonl)",
    ]
    return "\n".join(lines) + "\n"


def notices():
    lines = [
        "# Pinned source modules",
        "",
        "These are synthetic regressions. Upstream authors did not introduce the seeded defects. Original modules and associated notices retain their respective licenses. The D3 notice is embedded in the dashboard.",
        "",
    ]
    for k, pin in read("pins").items():
        base = f"https://github.com/{pin['repo']}/blob/{pin['rev']}/"
        links = " · ".join(f"[{f}]({base + f})" for f in [*pin["files"], FILES[k][0]])
        lines.append(f"- **{pin['repo']}** · {links} · [Local notice]({k}-LICENSE.txt)")
        require(
            (OUT / (k + "-LICENSE.txt")).read_text()
            == pin["files"][PROJECTS[k][2]].rstrip() + "\n",
            "notice mismatch",
        )
    return "\n".join(lines) + "\n"


def assets():
    d, p = read("summary"), read("inline")
    c = d["comparisons"]["full_combined"]
    t = d["totals"]
    lines = "\n".join(
        f"{k.title()}   {r['tokens']:,} tokens · {r['passed']}/16 passed" for k, r in t.items()
    )
    draft = f"""What should a coding agent see when it opens a file?

I tested GPT-6 Luna and GPT-6.1 Terra on eight regressions planted in real modules from four Python projects. Each agent had to request the module through a tool, then send a patch. The host ran the edited code in isolation.

Full kept every line. Trim hid comments, blank lines and docstrings while retaining line numbers. Combined also included a second example and more precise guidance on retry.

{lines}

Combined used {c["saved"]["tokens"]:.1f}% fewer tokens than full source. It finished faster on {c["faster"]} of 16 matched jobs.

The module was already known and the host was busy. The results cover a small, controlled task. You can inspect each reply, test result and token count in the dashboard.

{PUBLIC}

#CodingAgents #LLMEvaluation #OpenSource
"""
    return {
        "card.html": card(d),
        "index.html": explorer(d),
        "TABLES.md": tables(d, p),
        "NOTICES.md": notices(),
        "linkedin.txt": draft,
    }


def archive(check):
    kit = OUT / "glyphwire-22.zip"
    names = [
        "index.html",
        "card.pdf",
        "card.png",
        "linkedin.txt",
        "TABLES.md",
        "NOTICES.md",
        "PROTOCOL.md",
        "PREFETCH.md",
        *(k + "-LICENSE.txt" for k in PROJECTS),
    ]
    extras = [
        "live.jsonl",
        "grades.jsonl",
        "summary.json",
        "inline.jsonl",
        "inline-grades.jsonl",
        "inline.json",
        "pins.json",
        "reference.json",
        "upstream.json",
        "upstream-tests.json",
        "upstream-summary.json",
        "REPRODUCE.md",
    ]
    data = {k: (OUT / k).read_bytes() for k in names + extras}
    data["LICENSE"] = Path("LICENSE").read_bytes()
    if not check:
        with ZipFile(kit, "w") as z:
            for k, b in data.items():
                info = ZipInfo(k)
                info.external_attr = 0o100644 << 16
                z.writestr(info, b, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(kit) as z:
        require(
            z.namelist() == list(data) and all(z.read(k) == b for k, b in data.items()),
            "bad archive",
        )


if __name__ == "__main__":
    check = "--check" in sys.argv
    for k, v in assets().items():
        if check:
            require((OUT / k).read_text() == v, "asset drift " + k)
        else:
            (OUT / k).write_text(v)
    if check or "--zip" in sys.argv:
        archive(check)
