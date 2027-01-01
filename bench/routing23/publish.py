"""Build the offline study explorer and byte-check the portable evidence pack."""

import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from ..fallback.cases import read as old
from ..fallback.guest import cases
from ..fallback.ledger import require
from . import joint, study
from .index import OUT
from .report import describe


def trace(kind):
    one = kind == "single"
    if one:
        data = study.scored(OUT)
        jobs = study.schedule()
        rules = [study.SYSTEM, study.FORMAT, study.READ]
        grades = json.loads((OUT / "grades.json").read_text())
    else:
        data = joint.scored(OUT, kind)
        jobs = joint.jobs(OUT) if kind == "joint" else joint.bundle_jobs(OUT)
        rules = (
            [joint.RULE, joint.DEV, study.READ]
            if kind == "joint"
            else [joint.BUNDLE_RULE, joint.DEV]
        )
        grades = json.loads((OUT / (kind + "-grades.json")).read_text())
    refs = old("preflight")
    for r, (_, prompt, opts), grade in zip(data, jobs, grades, strict=True):
        v = describe(r, opts if one else None)
        k = r["task"]
        if one:
            top, sure = study.route(study.TASKS[k], opts)
            j = study.IDS[top]
            wanted = study.target(k, opts)
            group = ("literal" if sure else "weak") + ("-hit" if j == wanted else "-miss")
            note = f"Target {wanted} · Host ranked {j} first · Selective uses " + (
                "Eager" if sure else "Demand"
            )
            expected = refs[k]["fixed"]
            actual = [x for g in grade for x in (g["observed"] or [])]
            expr = cases(k)
        else:
            group = "partial" if "rounding" in k else "full"
            note = "Repair both named issues together. Check the third function against the original snapshot."
            expr = [x for t in joint.KEYS for x in cases(t)]
            expected = joint.fixtures(OUT)["checks"][k]
            actual = grade["observed"]
        check = "No observations. Proposal rejected or execution failed."
        if actual:
            check = "\n\n".join(
                ("✓" if a == b else "✗") + " " + e + "\nExpected " + str(a) + "\nObserved " + str(b)
                for e, a, b in zip(expr, expected, actual, strict=True)
            )
        details = {
            "Prompt and rules": "\n\n".join([*map(str, rules), prompt]),
            "Read responses": "\n\n".join(
                arg + " → " + study.answer(opts, arg) for arg in r["reads"]
            )
            or "No calls",
            "Proposed edit": r["reply"],
            "Behavior checks": check,
            "Usage by turn": f"Input and cached input {r['steps']}\nTotal output {r['output']}",
        }
        yield dict(
            key=v["task_id"],
            task=k,
            group=group,
            note=note,
            details=details,
            sure=v["sure"],
            tokens=v["prompt_tokens"] + v["completion_tokens"],
            cached=v["cached_prompt_tokens"],
            turns=v["turns"],
            **{
                key: r[key]
                for key in ("given", "arm", "model", "calls", "reads", "passed", "seconds")
            },
        )


def explorer():
    data = dict(single=list(trace("single")), joint=[*trace("joint"), *trace("bundle")])
    template = Path(__file__).with_name("explorer.html").read_text()
    return template.replace("__D3__", Path("bench/vendor/d3.min.js").read_text()).replace(
        "__DATA__", json.dumps(data).replace("<", "\\u003c")
    )


def pack(check):
    names = """JOINT.md PROTOCOL.md REPRODUCE.md bundle-grades.json bundle.jsonl
    card.html card.pdf card.png diagnostic.json glyphwire-studies.pdf grades.json
    index.html joint-fixtures.json joint-grades.json joint.jsonl linkedin.txt live.jsonl
    options.json summary.json"""
    files = {name: OUT / name for name in names.split()}
    files["LICENSE"] = Path("LICENSE")
    base = OUT.parent / "fallback"
    for p in [
        *sorted((base / "licenses").glob("*.txt")),
        base / "pins.json",
        base / "preflight.json",
    ]:
        files[str(p.relative_to(base))] = p
    contents = {k: p.read_bytes() for k, p in files.items()}
    report = (OUT / "README.md").read_text()
    start = report.index("[Offline explorer and evidence](")
    end = report.index(")", start) + 1
    url = "https://github.com/dmoliveira/glyphwire/tree/research/module-routing/"
    contents["README.md"] = (
        (report[:start] + "[Offline explorer](index.html)" + report[end:])
        .replace("(../../bench/", "(" + url + "bench/")
        .replace("(../fallback/licenses/)", "(licenses/)")
        .replace("(../fallback/pins.json)", "(pins.json)")
        .replace("(../", "(" + url + "results/")
        .encode()
    )
    archive = OUT / "glyphwire-23.zip"
    if check:
        with ZipFile(archive) as z:
            require(sorted(z.namelist()) == sorted(contents), "archive members")
            for k, data in contents.items():
                require(z.read(k) == data, k)
        return
    with ZipFile(archive, "w") as z:
        for k, data in sorted(contents.items()):
            z.writestr(ZipInfo(k), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    path = OUT / "index.html"
    if "--check" in sys.argv:
        require(path.read_text() == explorer(), "dashboard drift")
        pack(True)
    elif "--pack" in sys.argv:
        pack(False)
    else:
        path.write_text(explorer())
