"""Produce an offline, single-file companion to the frozen research archive."""

import argparse
import json
from html import escape
from pathlib import Path

from glyphwire.delta import select_frame

from . import diagnostics, navigate, verified_edits
from .native import cases
from .native_report import DEFAULT, DIAGNOSTICS, NAVIGATION, read_run, report
from .press import LOGO

SOURCE = Path(__file__).with_name("native_site")
OUTPUT = Path("docs/native/index.html")
LABELS = {
    "raw": "Original log",
    "tsv": "TSV",
    "labels": "Reversible log",
    "code": "Letter code",
    "line": "Return line",
}
FORMATS = {
    "raw": "Original log · operator",
    "tsv": "TSV · operator",
    "labels": "Reversible log · operator",
    "code": "Reversible log · two letters",
    "line": "Reversible log · full line",
}


def receipt(summary):
    primary = summary["comparisons"]["all"]["raw-labels"]
    stat = primary["all"]
    n = stat["base"]["n"]
    a, b = stat["base"]["ok"], stat["candidate"]["ok"]
    visible = [
        (f"{-stat['token_saving']:+.1f}%", "total tokens"),
        (f"{-stat['time_saving']:+.1f}%", "elapsed time"),
        (f"{a} → {b}", f"correct out of {n}"),
    ]
    html = "".join(
        f'<div class="measure"><strong>{v.replace("-", "−")}</strong><small>{label}</small></div>'
        for v, label in visible
    )
    verdict = {"positive": "Passed", "failed": "Failed", "inconclusive": "Inconclusive"}[
        primary["verdict"]
    ]
    lost, gained = len(primary["lost"]), len(primary["gained"])
    conclusion = (
        f"The second format lost {lost} previously correct answers and gained {gained}. "
        + "The timing interval includes a small slowdown."
    )
    return {"NUMBERS": html, "VERDICT": verdict, "HEADLINE": conclusion}


def table(summary):
    rows = []
    for arm, label in FORMATS.items():
        s = summary["summary"][arm]
        cells = [
            label,
            f"{s['ok']} / {s['n']}",
            s["delivered"],
            s["unsafe"],
            s["different_replies"],
            f"{s['tokens']:,}",
            f"{s['elapsed_seconds']:.2f} s",
        ]
        rows.append("<tr>" + "".join("<td>" + escape(str(c)) + "</td>" for c in cells) + "</tr>")
    return "\n".join(rows)


def comparison_groups(summary):
    """Reduce each group to the common fields read by the three viewers."""
    return {
        size: {
            name: {
                **{k: result[k] for k in ("verdict", "all", "same")},
                **{k: len(result[k]) for k in ("new_unsafe", "extra_turns", "lost", "gained")},
            }
            for name, result in group.items()
        }
        for size, group in summary["comparisons"].items()
    }


def payload(rows, summary):
    data = {"tasks": {}, "labels": LABELS, "groups": comparison_groups(summary)}
    for task in cases():
        logs = {arm: task.packet(arm) for arm in ("raw", "tsv", "labels")}
        data["tasks"][task.key] = dict(
            size=len(task.inputs),
            source=task.source,
            failed=logs["raw"].count("status=failed"),
            target="STOP" if task.current == task.expected else task.expected,
            logs=logs,
        )
    grouped = {}
    for r in rows:
        row = grouped.setdefault((r["task_id"], r["rep"]), {})
        row[r["arm"]] = dict(
            pos=r["pos"],
            reply=r["reply"],
            outcome=r["outcome"],
            tokens=r["prompt_tokens"] + r["completion_tokens"],
            time=r["elapsed_seconds"],
            turns=r["turns"],
            delivered=r["delivered"],
        )
    data["rows"] = [
        dict(task=task, rep=rep, runs=grouped[task, rep]) for task, rep in sorted(grouped)
    ]
    return data


def example():
    # Precompute the real selection for each demo setting. Never run user text.
    body = json.loads(Path("examples/edit-select.json").read_text())
    variants = {}
    for mask in range(1, 1 << len(body["checks"])):
        checks = [item for i, item in enumerate(body["checks"]) if mask & (1 << i)]
        for omit in (0, 1):
            choices = ["age>18", "age<=18"] if omit else body["choices"]
            frame = dict(body, checks=checks, choices=choices)
            variants[str(mask) + str(omit)] = dict(
                choices=choices, checks=checks, result=select_frame(frame)
            )
    archive = verified_edits.verify()
    return {"variants": variants, "counts": archive["counts"]}


def navigation(folder):
    _, rows = read_run(folder, navigate)
    scores = report(folder, rows, navigate)
    if scores != json.loads((folder / "summary.json").read_text()):
        raise ValueError("navigation study summary is stale")
    pairs = {
        q.key: dict(name=q.name, scope=q.scope, target=q.target, runs=[{}, {}])
        for q in navigate.cases()
    }
    for row in rows:
        pairs[row["task_id"]]["runs"][row["rep"]][row["arm"]] = dict(
            reply=row["reply"],
            outcome=row["outcome"],
            tokens=row["prompt_tokens"] + row["completion_tokens"],
            time=row["elapsed_seconds"],
            delivered=row["delivered"],
            pos=row["pos"],
        )
    return dict(
        direct=scores["direct"],
        summary=scores["summary"],
        tasks=pairs,
        groups=comparison_groups(scores)["all"],
    )


def lint_data(folder):
    _, rows = read_run(folder, diagnostics)
    scores = report(folder, rows, diagnostics)
    if scores != json.loads((folder / "summary.json").read_text()):
        raise ValueError("diagnostics summary is stale")
    examples = {}
    for task in diagnostics.cases():
        examples[task.key] = {
            "count": len(task.inputs),
            "name": task.name,
            "source": task.source,
            "answer": task.target,
            "lines": [line for name, line, *_ in task.inputs if name == task.name],
            "outputs": {a: task.packet(a) for a in diagnostics.ARMS},
            "sweeps": {
                a: [
                    {k: r[k] for k in ("outcome", "reply", "elapsed_seconds", "delivered", "pos")}
                    for r in rows
                    if r["task_id"] == task.key and r["arm"] == a
                ]
                for a in diagnostics.ARMS
            },
        }
    return {
        "examples": examples,
        "summary": scores["summary"],
        "groups": comparison_groups(scores),
    }


def build(folder, nav=NAVIGATION, lint=DIAGNOSTICS):
    _, rows = read_run(folder)
    summary = report(folder, rows)
    if summary != json.loads((folder / "summary.json").read_text()):
        raise ValueError("native study summary is stale")
    text = (SOURCE / "index.html").read_text()
    data = json.dumps(
        dict(
            payload(rows, summary),
            edits=example(),
            navigation=navigation(nav),
            lint=lint_data(lint),
        ),
        allow_nan=False,
        separators=(",", ":"),
        ensure_ascii=False,
    ).replace("<", "\\u003c")
    values = dict(
        CSS=(SOURCE / "style.css").read_text(),
        LOGO=LOGO,
        ARMS=table(summary),
        **receipt(summary),
        JS=(SOURCE.parent / "vendor" / "d3.min.js").read_text()
        + "\n"
        + (SOURCE / "report.js").read_text()
        + "\n"
        + (SOURCE / "inspect.js").read_text()
        + "\n"
        + (SOURCE / "lint.js").read_text(),
        DATA=data,
    )
    for key, value in values.items():
        text = text.replace("__" + key + "__", value)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--source", type=Path, default=DEFAULT)
    parser.add_argument("--navigation", type=Path, default=NAVIGATION)
    parser.add_argument("--diagnostics", type=Path, default=DIAGNOSTICS)
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()
    html = build(args.source, args.navigation, args.diagnostics)
    if args.check:
        if html != args.out.read_text():
            raise SystemExit("stale native report, run python -m bench.native_page")
        print("Native report matches 856 attempts, 37 direct lookups and 30 selection settings")
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(html)


if __name__ == "__main__":
    main()
