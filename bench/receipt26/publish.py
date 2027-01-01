"""Portable session explorer with a trace for each edit proposal and read."""

import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from ..fallback.cases import SITES, TASKS
from ..fallback.cases import read as fixture
from ..fallback.protocol import view
from . import host, host_grade
from .grade import scored
from .index import OUT
from .report import details
from .study import MODELS, SYSTEM, TOOLS, require, schedule


def explorer():
    prompts = {
        meta["binding"]: (dev, p) for m in range(len(MODELS)) for meta, dev, p in schedule(m)
    }
    records = []
    refs = fixture("preflight")
    for r in [*scored(), *host_grade.host_rows()]:
        metric = details(r)
        k = r["task"]
        if r["arm"] == "host":
            dev, p = host.LEAN, r["prompt"]
            system, tools = host.SYSTEM, TOOLS[:2]
        else:
            dev, p = prompts[r["binding"]]
            system, tools = SYSTEM, TOOLS
        trace = []
        for e, result in zip(r["trace"], r["responses"], strict=True):
            request = e["args"].get("edits", json.dumps(e["args"]))
            body = (
                request
                + "\n\n"
                + (
                    "See numbered source above."
                    if e["name"] == "read_source" and result == view(k, "full")
                    else result
                )
            )
            trace.append(dict(name=e["name"] + f" · {e['seconds']:.2f} s", body=body))
        hidden = r["hidden"]
        result = "No passing local edit."
        if hidden:
            queries = TASKS[k]["hidden"]
            expected = refs[k]["fixed"][-len(queries) :]
            actual = hidden["observed"] or [None] * len(queries)
            result = "\n\n".join(
                ("✓ " if a == b else "✗ ") + q + "\nExpected " + str(a) + "\nObserved " + str(b)
                for a, b, q in zip(expected, actual, queries, strict=True)
            )
        records.append(
            dict(
                id=metric["task_id"],
                project=SITES[metric["project"]][0],
                fresh=metric["prompt_tokens"] - metric["cached_prompt_tokens"],
                cached=metric["cached_prompt_tokens"],
                turns=metric["turns"],
                tools=r["tool_seconds"],
                other=metric["other_seconds"],
                result=result,
                trace=trace,
                prompt=p,
                instructions=system + "\n" + dev + "\n" + json.dumps(tools, indent=2),
                source=view(k, "full"),
                **{
                    f: r[f]
                    for f in (
                        "task",
                        "arm",
                        "model",
                        "calls",
                        "steps",
                        "reply",
                        "passed",
                        "output",
                        "status",
                    )
                },
            )
        )
    template = Path(__file__).with_name("explorer.html").read_text()
    return template.replace("__D3__", Path("bench/vendor/d3.min.js").read_text()).replace(
        "__DATA__", json.dumps(records).replace("<", "\\u003c")
    )


def pack(check):
    names = """diagnostic.json PROTOCOL.md REPRODUCE.md card.html card.pdf card.png glyphwire-studies.pdf index.html linkedin.txt summary.json sources.json model-0.jsonl model-1.jsonl reserved.json wire.json""".split()
    names.extend(["HOST.md", "stop.json"])
    names.extend(
        "host/" + n for n in ("model-0.jsonl", "model-1.jsonl", "reserved.json", "summary.json")
    )
    contents = {n: (OUT / n).read_bytes() for n in names}
    contents["LICENSE"] = Path("LICENSE").read_bytes()
    base = OUT.parent / "fallback"
    for p in [
        base / "pins.json",
        base / "preflight.json",
        *sorted((base / "licenses").glob("*.txt")),
    ]:
        contents[str(p.relative_to(base))] = p.read_bytes()
    archive = OUT / "glyphwire-26.zip"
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
