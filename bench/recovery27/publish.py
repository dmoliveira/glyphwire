"""Build an offline paired dashboard and deterministic archive."""

import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from ..receipt26.index import read
from .report import OUT, details, load, require, s, scored


def explorer():
    data = []
    sources = read()
    it = iter(scored(OUT))
    rescue = iter(load(line) for line in (OUT / "rescue.jsonl").read_text().splitlines())
    for m in range(2):
        for b in s.rows(OUT, m):
            item = dict(first=b["short_first"], model=s.MODELS[m], feedback=b["first"]["feedback"])
            item["source"] = next(iter(sources[b["first"]["task"]].values()))
            item["initial"] = b["first"]["reply"]
            for arm in ("short", "fresh", "keep", "rescue"):
                r = next(it)
                require(r["arm"] == arm, "order")
                d = details(r)
                item["id"] = d["task_id"]
                v = next(rescue) if arm == "rescue" and "keep" in b else b.get(arm, b["first"])
                item[arm] = d | dict(
                    retry=r["retry"],
                    reply=v["reply"],
                    marginal=v["output"] + sum(n for n, c in v["steps"])
                    if arm != "short" and "keep" in b
                    else None,
                )
            data.append(item)
    require(next(it, None) is None, "trailing records")
    template = Path(__file__).with_name("explorer.html").read_text()
    return template.replace("__D3__", Path("bench/vendor/d3.min.js").read_text()).replace(
        "__DATA__", json.dumps(data).replace("<", "\\u003c")
    )


def pack(check):
    names = "diagnostic.json PROTOCOL.md RESCUE.md REPRODUCE.md model-0.jsonl model-1.jsonl rescue.jsonl reserved.json summary.json card.html card.png card.pdf glyphwire-studies.pdf linkedin.txt index.html".split()
    contents = {n: (OUT / n).read_bytes() for n in names}
    contents["LICENSE"] = Path("LICENSE").read_bytes()
    contents["sources.json"] = (OUT.parent / "receipt26/sources.json").read_bytes()
    base = OUT.parent / "fallback"
    for p in [
        base / "pins.json",
        base / "preflight.json",
        *sorted((base / "licenses").glob("*.txt")),
    ]:
        contents[str(p.relative_to(base))] = p.read_bytes()
    path = OUT / "glyphwire-27.zip"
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
    path = OUT / "index.html"
    if "--check" in sys.argv:
        require(path.read_text() == explorer(), "dashboard")
        pack(True)
    elif "--pack" in sys.argv:
        pack(False)
    else:
        path.write_text(explorer())
