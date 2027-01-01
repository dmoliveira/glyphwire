"""Check new calls against the frozen follow-up and count success by test source."""

import json
from itertools import combinations
from math import isfinite

from glyphwire._json import dump

from ..fallback.report import evaluate
from ..upstream.patches import identity
from .contrast import HINTS, ISSUES, STYLES, probes, schedule, validate_probes
from .protocol import parse
from .report import bind, raw_files
from .sources import OUT
from .trial import records, references, require


def misses(root, refs):
    rows, _, _, trace = bind(raw_files(root))
    found = []
    for row in rows:
        if not row["escapes"]:
            continue
        _, grade = trace[row["job"]][-1]
        r = refs[row["task"]]
        changed = [j + 7 for j in grade["failed"] if j + 7 in r["changes"]]
        unchanged = [j + 7 for j in grade["failed"] if j + 7 not in r["changes"]]
        found.append(dict(job=row["job"], key=row["task"], changed=changed, unchanged=unchanged))
    return found


def outcomes(values, n):
    require(
        type(values) is list
        and len(values) == n
        and all(
            type(x) is list and len(x) == 2 and x[0] in ("return", "raise") and type(x[1]) is str
            for x in values
        ),
        "outcome shape",
    )


def analyze(root=OUT):
    refs = references()
    validate_probes(refs)
    missed = misses(root, refs)
    require({v["key"] for v in missed} == set(ISSUES), "selection")
    files = ["contrast", "contrast-grades", "contrast-reference"]
    src = {k: root / (k + ".jsonl") for k in files}
    calls, grades, (ref,) = [records(src[k]) for k in files]
    require(set(ref) == set(HINTS), "missing reference")
    for k, q in probes().items():
        new = ref[k]
        for s in ("before", "after"):
            outcomes(new[s], len(q))
        require(q == new["cases"] and new["before"] != new["after"], "invalid cases")
    rows = []
    for (meta, _), r, g in zip(schedule(refs), calls, grades, strict=True):
        k = meta["key"]
        require(
            meta.items() <= r.items()
            and r["calls"] == 0
            and type(r["output"]) is int
            and r["output"] > 0
            and len(r["steps"]) == 1
            and all(type(t) is int for t in r["steps"][0])
            and isfinite(r["seconds"])
            and r["seconds"] > 0,
            "request record",
        )
        n, c = r["steps"][0]
        require(n > 0 and 0 <= c <= n, "usage")
        state = parse(k, "trim", r["reply"])
        require(g["record"] == identity(dump(r)) and state.items() <= g.items(), "grade binding")
        new, old = ref[k]["after"], refs[k]["fixed"]
        obs = g["observed"]
        require((obs is None) == (state["patch"] is None), "missing observations")
        if obs is not None:
            outcomes(obs, len(new) + len(old))
        fail = [i for i, a in enumerate(new + old) if obs is None or a != obs[i]]
        before = [i - len(new) for i in fail if i >= len(new)]
        after = [i for i in fail if i < len(new)]
        rows.append(
            dict(
                id=k + "/" + r["model"],
                style=r["style"],
                selected=k in ISSUES,
                turns=1,
                passed=not after,
                old=not before,
                both=not fail,
                new_failures=after,
                old_failures=before,
                input=n,
                output=r["output"],
                cached=c,
                tokens=n + r["output"],
                elapsed=r["seconds"],
                sessions=[r["steps"]],
            )
        )
    groups = {k: {r["id"]: r for r in rows if r["style"] == k} for k in STYLES}
    compare = {}
    for a, b in combinations(STYLES, 2):
        pairs = [(v, groups[b][i]) for i, v in groups[a].items()]
        compare[a + "_" + b] = dict(
            efficiency=evaluate(pairs),
            gained=[p["id"] for p, q in pairs if q["passed"] and not p["passed"]],
            lost=[p["id"] for p, q in pairs if p["passed"] and not q["passed"]],
        )
    totals = {}
    for k, g in groups.items():
        stats = {
            f: sum(r[f] for r in g.values())
            for f in ("tokens", "input", "cached", "output", "passed", "old", "both")
        }
        stats["affected"] = sum(r["passed"] and r["selected"] for r in g.values())
        totals[k] = stats
    return dict(
        digests={k: identity(p.read_text()) for k, p in src.items()},
        misses=missed,
        rows=rows,
        totals=totals,
        comparisons=compare,
    )


def tables(result):
    ms = result["misses"]
    n = sum(bool(m["changed"]) and not m["unchanged"] for m in ms)
    rows = result["rows"]
    lines = [
        "# Does a second example help?",
        "",
        f"Of {len(ms)} main-study patches that passed local checks but failed reserved tests, {n} disagreed only where behavior had changed between revisions. We chose all three affected bugs and three controls, wrote new requirements after seeing the misses, then [froze the follow-up](CONTRAST.md).",
        "",
        "Both models saw three treatments in fresh threads. All 36 calls used the same trimmed numbered format with no retries. The baseline was rerun. The main comparison uses 96 additional cases withheld from the prompts, 16 per function. A single wrong outcome fails that function. The last two columns include tests that informed the treatment.",
        "",
        "| Prompt | Input | Output | Total | New cases | Affected | Controls | Old cases | Both sets |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for k, r in result["totals"].items():
        lines.append(
            f"| {k.title()} | {r['input']:,} | {r['output']:,} | {r['tokens']:,} | {r['passed']}/12 | {r['affected']}/6 | {r['passed'] - r['affected']}/6 | {r['old']}/12 | {r['both']}/12 |"
        )
    lines += [
        "",
        "## Paired outcomes on new cases",
        "",
        "The entries show passes and total tokens. Each cell covers one fresh call to Luna and one to Terra. Each treatment shares the same source. The example adds one formerly reserved input and its expected output. The rule adds a short requirement instead.",
        "",
        "| Function | Original | Example | Rule | Extra requirement in the rule arm |",
        "|---|---:|---:|---:|---|",
    ]
    for k, (_, rule) in HINTS.items():
        entries = []
        for style in STYLES:
            matches = [r for r in rows if r["id"].split("/")[0] == k and r["style"] == style]
            entries.append(
                f"{sum(r['passed'] for r in matches)}/2 · {sum(r['tokens'] for r in matches):,}"
            )
        lines.append("| " + " | ".join([k, *entries, rule]) + " |")
    lines += ["", "| Comparison | Passes gained | Passes lost |", "|---|---|---|"]
    for k, r in result["comparisons"].items():
        flags = [", ".join(r[z]) or "—" for z in ("gained", "lost")]
        lines.append("| " + " | ".join([k.replace("_", " → "), *flags]) + " |")
    lines.extend(
        [
            "",
            "Every job took one turn. We exclude the effort to write the rule or find the second example. These six functions were selected with knowledge of earlier outcomes. Nearby cases share failure modes, so 96 inputs are not 96 independent repairs. Additional requirements need a trusted source. The author already knew the reference change here.",
            "",
            "[Design](CONTRAST.md) · [Generation and checks](../../bench/checked_edits/contrast.py) · [Calls](contrast.jsonl) · [New references](contrast-reference.jsonl) · [Grades](contrast-grades.jsonl) · [Full comparison](contrast-summary.json)",
        ]
    )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    result = analyze()
    (OUT / "contrast-summary.json").write_text(json.dumps(result, indent=2) + "\n")
    (OUT / "CONTRAST-RESULTS.md").write_text(tables(result))
    print(result["totals"])
