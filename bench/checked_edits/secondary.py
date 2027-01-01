"""Derive the two exploratory analyses. Never fold extra calls into the main trial."""

import json

from ..upstream.patches import identity
from . import counted, followup
from .report import bind, raw_files
from .sources import OUT


def totals(rows):
    return dict(
        n=len(rows),
        passed=sum(r["passed"] for r in rows),
        **{k: sum(r[k] for r in rows) for k in ("input", "output", "tokens")},
    )


def analysis(root=OUT):
    new = followup.analyze(root)
    _, _, side, trace = bind(raw_files(root))
    data = {"no_feedback": totals([a for a, b in side]), "original": totals([b for a, b in side])}
    for k in ("english", "fields"):
        data[k] = totals([r for r in new if r["format"] == k])
    split = []
    for r in new:
        if r["format"] != "split":
            continue
        group = trace[r["job"]]
        saved = 0
        if r["attempt"] == 1 and len(group) == 2 and r["passed"]:
            reply = group[1][0]
            saved = reply["steps"][0][0] + reply["output"]
        split.append(
            dict(
                **r,
                avoided=saved,
                original_pass=not group[-1][0]["failed"] and not group[-1][1]["failed"],
            )
        )
    pilot = counted.analyze(root)
    pilot_totals = {k: totals([r for r in pilot if r["style"] == k]) for k in ("unique", "counted")}
    files = ["diagnostics", "diagnostic-grades", "counted", "counted-grades"]
    digests = {k: identity((root / (k + ".jsonl")).read_text()) for k in files}
    return dict(
        digests=digests,
        diagnostics=data,
        items=new,
        split=split,
        repeat=pilot,
        formats=pilot_totals,
    )


def tables(data):
    lines = [
        "# Additional experiments · Scope and repetition",
        "",
        "These experiments were designed after observing failures in the main run. The selected problems favor formats that directly address those failures. The data below never enter the primary cost, accuracy or speed totals.",
        "",
        "## Which diagnostic helped on a second call?",
        "",
        "The first two rows reuse the [original study](PROTOCOL.md). English and fields are new calls on precisely the same failed starts. Both show the allowed body range, preserve the signature and docstring, and specify the first failure. The behavioral diagnostic requires an exact exception class. The scope diagnostic identifies prohibited lines. All rows charge only the second attempt.",
        "",
        "| Retry message | Calls | Input | Output | Total tokens | Passed |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    names = dict(
        original="Original diagnostic",
        no_feedback="No feedback",
        english="Explicit English",
        fields="Compact fields",
        unique="Unique only",
        counted="Count allowed",
    )

    def row(k, t):
        return f"| {names[k]} | {t['n']} | {t['input']:,} | {t['output']:,} | {t['tokens']:,} | {t['passed']}/{t['n']} |"

    lines.extend(row(k, t) for k, t in data["diagnostics"].items())
    lines += [
        "",
        "The two later arms alternate order. The original calls occurred earlier. This small, selected comparison does not estimate a general success rate.",
        "",
        "## Separate out-of-scope documentation edits",
        "",
        "We replayed only the executable portion of edits that also tried to change the docstring. Each original proposal remains in the live ledger. Identical proposals from the same job can appear twice. A hypothetical skipped retry is shown only if the original first proposal would have passed every check.",
        "",
        "| Job | Attempt | Body passed all cases | Actual final pass | Possible skipped tokens |",
        "|---:|---:|---|---|---:|",
    ]

    def yn(x):
        return "yes" if x else "no"

    for v in data["split"]:
        lines.append(
            f"| {v['job']} | {v['attempt']} | {yn(v['passed'])} | {yn(v['original_pass'])} | {v['avoided']} |"
        )
    lines += [
        "",
        "Leaving the original documentation in place can create a contradiction. For example, the old description says the time formatter rounds when the repaired function truncates. Keep that edit for explicit review.",
        "",
        "## Repeated exact strings",
        "",
        "A model can optionally request a replacement at every identical read of an attribute or at every identical string literal. It must supply the exact number of occurrences. Each task has two fresh calls per model, one in each format. The Jinja and packaging tasks are historical. We designed the other two functions to exercise cases where only one branch should change.",
        "",
        "| Edit language | Calls | Input | Output | Total tokens | Passed |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    lines.extend(row(k, t) for k, t in data["formats"].items())
    lines += [
        "",
        "| Function | Model | Requested language | Parsed operation or error | Passed | Tokens |",
        "|---|---|---|---|---|---:|",
    ]
    for r in data["repeat"]:
        lines.append(
            f"| {r['key']} | {r['model']} | {names[r['style']]} | {r['kind']} | {yn(r['passed'])} | {r['tokens']} |"
        )
    lines += [
        "",
        "[Diagnostic design](FOLLOWUP.md) · [Count design](COUNTED.md) · [Analysis](secondary.json) · [Diagnostic calls](diagnostics.jsonl) · [Grades and split proposals](diagnostic-grades.jsonl) · [Edit calls](counted.jsonl) · [Edit grades](counted-grades.jsonl)",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    obj = analysis()
    (OUT / "secondary.json").write_text(json.dumps(obj, indent=2) + "\n")
    (OUT / "SECONDARY.md").write_text(tables(obj))
    print(obj["diagnostics"], obj["formats"], flush=True)
