"""Portable D3 dashboard, trace summaries and self-contained archive."""

import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from ..fallback.cases import SITES
from ..fallback.protocol import PINS
from . import controls, labels, shared
from .fixtures import OUT
from .report import analyze, records
from .study import DEV, MODELS, SYSTEM, TASKS, jobs, require


def artifacts():
    prompts = {
        meta["binding"]: SYSTEM + "\n" + (DEV | labels.FORMATS)[meta["arm"]] + "\n" + p
        for m in range(len(MODELS))
        for schedule in (jobs, labels.jobs)
        for meta, p in schedule(m)
    }
    data = {}
    for r in records():
        k = r["task"]
        t = TASKS[k]
        item = data.setdefault(
            k + " / " + r["model"],
            dict(hint=t["hint"], target=t["target"], model=r["model"], group=r["group"]),
        )
        tokens = sum(n for n, c in r["steps"]) + r["output"]
        item[r["arm"]] = dict(
            prompt=prompts[r["binding"]],
            tokens=tokens,
            first=r["first_tokens"],
            retry=tokens - r["first_tokens"],
            correct=int(r["passed"]),
            immediate=int(r["first"]),
            status=r["status"],
            steps=len(r["steps"]),
            seconds=r["seconds"],
            question=r["clarification"],
            reply=r["reply"],
            answer=r.get("continuation", {}).get("reply"),
        )
    html = (
        Path(__file__)
        .with_name("explorer.html")
        .read_text()
        .replace("__D3__", Path("bench/vendor/d3.min.js").read_text())
        .replace("__DATA__", json.dumps(data).replace("<", "\\u003c"))
    )
    links = [
        "# Original sources",
        "",
        "Excerpts are dedented. Each link uses the pinned parent commit. See the bundled upstream licenses in the ZIP or [the license directory](../fallback/licenses/).",
        "",
    ]
    for k, t in TASKS.items():
        repo, prefix, _ = SITES[t["repo"]]
        file = prefix.split("/")[0] + "/" + t["file"] if prefix.startswith("src/") else t["file"]
        url = f"https://github.com/{repo}/blob/{PINS[t['pin']]['parent']}/{file}#L{t['start']}"
        links.append(f"- [{repo} · {k}]({url})")
    return {
        "index.html": html,
        "shared/summary.json": json.dumps(shared.analyze(), indent=2) + "\n",
        "controls.json": json.dumps(controls.analyze(), indent=2) + "\n",
        "summary.json": json.dumps(analyze(), indent=2) + "\n",
        "SOURCES.md": "\n".join(links) + "\n",
    }


def pack(check):
    names = "PROTOCOL.md shared/model-0.jsonl shared/model-1.jsonl shared/summary.json controls.json LABELS.md REPRODUCE.md SOURCES.md fixtures.json model-0.jsonl model-1.jsonl labels/model-0.jsonl labels/model-1.jsonl summary.json card.html card.png card.pdf glyphwire-studies.pdf linkedin.txt index.html".split()
    contents = {n: (OUT / n).read_bytes() for n in names}
    contents["LICENSE"] = Path("LICENSE").read_bytes()
    for p in sorted((OUT.parent / "fallback/licenses").glob("*.txt")):
        contents["licenses/" + p.name] = p.read_bytes()
    path = OUT / "glyphwire-29.zip"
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
