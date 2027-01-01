"""Rebuild derived data and offline explorer. All source is generated locally."""

import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from . import operation, report
from .audit import audit
from .controls import controls
from .study import OUT, TASKS, require, source


def artifacts():
    data = {}
    for r in [*report.records(), *operation.op_records(OUT)]:
        k = r["task"]
        item = data.setdefault(
            k + "/" + r["model"],
            dict(
                task=k,
                model=r["model"],
                targets=TASKS[k]["targets"],
                start=TASKS[k]["start"],
                original=source(k),
                shifted=source(k, True),
            ),
        )
        scorer = operation.assess if r["arm"] == "operation" else report.score
        item[r["arm"]] = dict(
            reply=r["reply"],
            input=r["steps"][0][0],
            output=r["output"],
            seconds=r["seconds"],
            status=[scorer(r, b)["status"] for b in (False, True)],
        )
        if r["arm"] == "line":
            item["infer"] = [report.score(r, b, True)["status"] for b in (False, True)]
    html = (
        Path(__file__)
        .with_name("explorer.html")
        .read_text()
        .replace("__D3__", Path("bench/vendor/d3.min.js").read_text())
        .replace("__DATA__", json.dumps(data).replace("<", "\\u003c"))
    )
    return {
        "index.html": html,
        **{
            k + ".json": json.dumps(v, indent=2) + "\n"
            for k, v in (
                ("audit", audit()),
                ("controls", controls()),
                ("summary", report.analyze()),
                ("operation/summary", operation.analyze(OUT)),
            )
        },
    }


def pack(check):
    names = "PROTOCOL.md OPERATION.md REPRODUCE.md audit.json coverage.json controls.json model-0.jsonl model-1.jsonl operation/model-0.jsonl operation/model-1.jsonl summary.json operation/summary.json card.html card.png card.pdf glyphwire-studies.pdf linkedin.txt index.html".split()
    contents = {n: (OUT / n).read_bytes() for n in names}
    contents["LICENSE"] = Path("LICENSE").read_bytes()
    path = OUT / "glyphwire-28.zip"
    if check:
        with ZipFile(path) as z:
            require(sorted(z.namelist()) == sorted(contents), "members")
            for k, v in contents.items():
                require(z.read(k) == v, k)
    else:
        with ZipFile(path, "w") as z:
            for k, v in sorted(contents.items()):
                z.writestr(ZipInfo(k), v, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    if "--pack" in sys.argv:
        pack(False)
    elif "--check" in sys.argv:
        for name, text in artifacts().items():
            require((OUT / name).read_text() == text, name)
        pack(True)
    else:
        for name, text in artifacts().items():
            (OUT / name).write_text(text)
