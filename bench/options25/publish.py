"""Render the offline inspector and verify a deterministic share archive."""

import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from . import transfer
from .cases import OUT, details, require, rule, tests
from .report import records
from .study import DEV, LEAN, MODELS, SYSTEM, jobs, short_jobs


def explorer():
    traces = []
    metadata = {}
    for part, plan in [("", jobs), ("short", short_jobs)]:
        grades = json.loads((OUT / part / "grades.json").read_text())
        for m, group in zip(range(len(MODELS)), grades["records"], strict=True):
            for (meta, prompt), g in zip(plan(m), group, strict=True):
                metadata[meta["model"], meta["binding"]] = (
                    prompt,
                    g["observed"],
                    LEAN if part else DEV,
                )
    for r in records():
        prompt, observations, dev = metadata[r["model"], r["binding"]]
        k = r["task"]
        values = observations or [None] * 32
        lines = []
        for i, (t, value) in enumerate(zip(tests(k), values, strict=True)):
            lines.append(
                ("✗" if i in r["failed"] else "✓")
                + " "
                + t["call"]
                + "\nExpected "
                + t["want"][1]
                + " · Got "
                + (value[1] if value else "no result")
            )
        n = sum(x for x, _ in r["steps"])
        traces.append(
            dict(
                id=k + "/" + r["model"],
                group=details(k)[0],
                prompt=prompt,
                input=n,
                tokens=n + r["output"],
                rule=rule(k, r["arm"].removeprefix("short-")),
                results=lines,
                details={
                    "Matching orders": "\n".join(r["matched_orders"])
                    or "No order matched every observation",
                    "Model instructions": SYSTEM + "\n" + dev,
                    "Full request": prompt,
                    "Checks": "\n\n".join(lines),
                },
                **{
                    f: r[f]
                    for f in (
                        "task",
                        "arm",
                        "model",
                        "seconds",
                        "passed",
                        "output",
                        "status",
                        "reply",
                        "failed",
                    )
                },
            )
        )
    folder = OUT / "transfer"
    refs = transfer.references()
    data = iter(transfer.scored(folder))
    for m, grades in enumerate(json.loads((folder / "grades.json").read_text())):
        for (_, system, dev, prompt), g in zip(transfer.schedule(m), grades, strict=True):
            r = next(data)
            k = r["task"]
            ref = refs[k]
            obs = g["observed"] or [None] * len(ref["cases"])
            lines = [
                ("✗" if i in r["failed"] else "✓")
                + " "
                + expr
                + "\nExpected "
                + str(want)
                + " · Got "
                + str(got)
                for i, (expr, want, got) in enumerate(
                    zip(ref["cases"], ref["fixed"], obs, strict=True)
                )
            ]
            n = sum(a for a, b in r["steps"])
            traces.append(
                dict(
                    id="history/" + k + "/" + r["model"],
                    group="history",
                    prompt=prompt,
                    input=n,
                    tokens=n + r["output"],
                    rule=transfer.history.CASES[k][0],
                    results=lines,
                    details={
                        "Model instructions": system + "\n" + dev,
                        "Checks": "\n\n".join(lines),
                    },
                    **{
                        f: r[f]
                        for f in (
                            "task",
                            "arm",
                            "model",
                            "seconds",
                            "passed",
                            "output",
                            "status",
                            "reply",
                            "failed",
                        )
                    },
                )
            )
    require(next(data, None) is None, "transfer count")
    template = Path(__file__).with_name("explorer.html").read_text()
    return template.replace("__D3__", Path("bench/vendor/d3.min.js").read_text()).replace(
        "__DATA__", json.dumps(traces).replace("<", "\\u003c")
    )


def pack(check):
    names = """ambiguity.json TRANSFER.md transfer/summary.json PROTOCOL.md SHORT.md REPRODUCE.md card.html card.pdf card.png glyphwire-studies.pdf index.html linkedin.txt summary.json""".split()
    for prefix in ("", "short/", "transfer/"):
        names.extend(prefix + name for name in ("grades.json", "model-0.jsonl", "model-1.jsonl"))
    contents = {n: (OUT / n).read_bytes() for n in names}
    contents["LICENSE"] = Path("LICENSE").read_bytes()
    originals = OUT.parent / "edits"
    for p in [
        originals / "NOTICES.md",
        originals / "pins.json",
        originals / "reference.json",
        *sorted((originals / "licenses").glob("*.txt")),
    ]:
        contents[str(p.relative_to(originals))] = p.read_bytes()
    archive = OUT / "glyphwire-25.zip"
    if check:
        with ZipFile(archive) as z:
            require(sorted(z.namelist()) == sorted(contents), "members")
            for k, v in contents.items():
                require(z.read(k) == v, k)
    else:
        with ZipFile(archive, "w") as z:
            for k, v in sorted(contents.items()):
                z.writestr(ZipInfo(k), v, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    path = OUT / "index.html"
    if "--check" in sys.argv:
        require(path.read_text() == explorer(), "dashboard")
        pack(True)
    elif "--pack" in sys.argv:
        pack(False)
    else:
        path.write_text(explorer())
