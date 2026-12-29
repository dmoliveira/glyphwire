"""Turn recorded outcomes into the offline social deck and downloadable text."""

import argparse
import json
from html import escape
from pathlib import Path

SOURCE = Path(__file__).with_name("share")
LOGO = """<svg width="40" height="38" viewBox="0 0 40 38" aria-hidden="true">
<path d="M7 7H33L7 31H33M7 19H33" stroke="currentColor" fill="none" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="7" cy="7" r="4.8" fill="#f69861"/><circle cx="33" cy="31" r="4.8" fill="#f69861"/></svg>"""
FAMILIES = {
    "logs": "Worker logs",
    "events": "JSON Lines",
    "issues": "Issue pages",
    "search": "Search hits",
    "catalog": "Inventory",
    "tiny": "Tiny object",
}
LABELS = (
    "Agent communication",
    "The vocabulary",
    "Routing",
    "Tool tables",
    "Mixed tasks",
    "Six tool settings",
    "A fresh test",
    "Table retest",
    "Codex MCP client",
    "Local agent loop",
    "Your experiment",
)


def evidence(root):
    def summary(name):
        return json.loads((root / name / "summary.json").read_text())

    records = summary("records")["All tasks"]["comparisons"]["brief"]["all"]
    logs = summary("logclient")["All tasks"]["comparisons"]["brief"]["all"]
    ci = summary("workflow")["All tasks"]
    agent = ci["comparisons"]["brief"]["all"]
    ci_rows = []
    for arm, label in [("brief", "Original"), ("tsv", "TSV"), ("wire", "Glyphwire")]:
        s = ci["summary"][arm]
        ci_rows.append(
            f'<div class="measure"><span>{label}</span><b>{s["tokens"]:,} · {s["ok"]}/{s["n"]}</b></div>'
        )
    lo, hi = agent["time_ci"]
    status = (
        "Timing was inconclusive."
        if lo <= 0 <= hi
        else f"Total time fell {agent['time_saving']:.1f}%."
    )
    timing = f"{status} The 95% interval for time saved was {lo:+.1f}% to {hi:+.1f}%."
    routes = summary("selection")["All tasks"]["summary"]
    route_bars = []
    for arm, label in [
        ("english", "English sentences"),
        ("brief", "Terse commands"),
        ("wire", "Two-letter codes"),
    ]:
        stats = routes[arm]
        width = 100 * stats["elapsed_seconds"] / routes["english"]["elapsed_seconds"]
        route_bars.append(
            f'<div class="measure"><span>{label}</span><span>{stats["elapsed_seconds"]:.2f} s · {stats["ok"]}/96</span></div>'
            f'<div class="rail"><i style="width:{width:.3f}%"></i></div>'
        )
    pairs = {}
    for line in (root / "holdout" / "observations.jsonl").read_text().splitlines():
        r = json.loads(line)
        pairs.setdefault((r["task_id"], r["rep"]), {})[r["arm"]] = r["passed"]
    labels = {
        (True, True): "both",
        (False, False): "neither",
        (True, False): "bad",
        (False, True): "gain",
    }
    dots = "".join(
        f'<i class="{labels[v["brief"], v["wire"]]}"></i>' for _, v in sorted(pairs.items())
    )
    transfer = summary("transfer")
    bars = []
    for family, name in FAMILIES.items():
        s = transfer[family]["comparisons"]["brief"]["all"]
        a, b, p = s["base"]["ok"], s["candidate"]["ok"], s["token_saving"]
        cls = " regressed" if a > b else ""
        bars.append(
            f'<div class="mini-row{cls}"><div>{name}</div><div class="rail"><i style="width:{p}%"></i></div><b>{p:.1f}%</b><code>{a} → {b}</code></div>'
        )
    grids = summary("rowgrids")["All tasks"]["summary"]
    rows = []
    for key, label in (
        ("brief", "JSON"),
        ("toon", "TOON"),
        ("csv", "CSV"),
        ("keyed", "ID vectors"),
        ("wire", "New rows"),
    ):
        stats = grids[key]
        width = 100 * stats["tokens"] / grids["brief"]["tokens"]
        rows.append(
            f'<div class="mini-row"><div>{label}</div><div class="rail"><i style="width:{width:.3f}%"></i></div>'
            f"<b>{stats['tokens']:,}</b><code>{stats['ok']}/{stats['n']}</code></div>"
        )
    return {
        "__CI_ROWS__": "".join(ci_rows),
        "__CI_TIMING__": timing,
        "__CI_SAVING__": f"{agent['token_saving']:.1f}%",
        "__CI_TURNS__": str(agent["candidate"]["turns"]),
        "__ROW_BARS__": "".join(rows),
        "__TABLE_SAVING__": f"{records['token_saving']:.1f}%",
        "__TABLE_REMAIN__": f"{100 - records['token_saving']:.3f}",
        "__LOG_SAVING__": f"{logs['token_saving']:.1f}%",
        "__LOG_REMAIN__": f"{100 - logs['token_saving']:.3f}",
        "__LOG_RAW__": f"{logs['base']['elapsed_seconds']:.2f}",
        "__LOG_TIME__": f"{logs['candidate']['elapsed_seconds']:.2f}",
        "__LOG_FASTER__": f"{logs['time_saving']:.1f}%",
        "__POINTS__": dots,
        "__ROUTE_BARS__": "".join(route_bars),
        "__TOOL_BARS__": "".join(bars),
    }


def build(root=Path("results")):
    html = (SOURCE / "index.html").read_text()
    text = (SOURCE / "linkedin.txt").read_text()
    deck = (SOURCE / "slides.html").read_text()
    for field, value in evidence(root).items():
        deck = deck.replace(field, value)
    pages = deck.strip().removesuffix("</section>").split("</section>")
    slides = []
    for i, (page, label) in enumerate(zip(pages, LABELS, strict=True), 1):
        start, body = page.strip().split(">", 1)
        slides.append(
            f'{start} aria-label="Page {i} of {len(pages)}">'
            f'<div class="top"><div class="cardmark">{LOGO} Glyphwire</div><div class="eyeline">{label}</div></div>'
            f'<div class="sheet-body">{body}</div>'
            f'<div class="foot"><a href="https://dmoliveira.github.io/glyphwire/">dmoliveira.github.io/glyphwire</a>'
            f"<span><i></i>{i:02} / {len(pages):02}</span></div></section>"
        )
    return (
        html.replace("__STYLE__", (SOURCE / "style.css").read_text())
        .replace("__LOGO__", LOGO)
        .replace("__SLIDES__", "\n".join(slides))
        .replace("__POST__", escape(text))
    )


def write(check=False):
    folder = Path("docs/share")
    for name, content in (
        ("index.html", build()),
        ("linkedin.txt", (SOURCE / "linkedin.txt").read_text()),
    ):
        file = folder / name
        if check:
            if file.read_text() != content:
                raise ValueError(f"stale public asset {name}")
        else:
            folder.mkdir(exist_ok=True, parents=True)
            file.write_text(content)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    write(p.parse_args().check)
