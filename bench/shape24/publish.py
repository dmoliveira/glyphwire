"""Study 24 browser explorer and portable evidence."""

import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .report import records
from .study import CONTROLS, MODELS, OUT, compact_jobs, jobs, joint, old, require


def explorer():
    by = {
        meta["binding"]: (prompt, system, dev, spec)
        for m in range(len(MODELS))
        for plan in (jobs, compact_jobs)
        for meta, prompt, system, dev, spec in plan(m)
    }
    traces = []
    for r in records():
        prompt, system, dev, spec = by[r["binding"]]
        k = r["task"]
        joint_case = k in CONTROLS
        failed = []
        for key, indices in r["misses"].items():
            tests = (
                [x for task in joint.KEYS for x in joint.cases(task)]
                if joint_case
                else old.calls(key)
            )
            failed.extend(tests[i] for i in indices)
        details = {
            "Instructions": system + "\n" + dev,
            "Response schema": json.dumps(spec, indent=2) if spec else "None",
            "Failed checks": "\n".join(failed)
            or ("All passed" if r["passed"] else "Rejected or unavailable"),
        }
        n = sum(x for x, _ in r["steps"])
        traces.append(
            dict(
                id=k + "/" + r["model"],
                group="joint" if joint_case else "batch",
                prompt=prompt,
                input=n,
                tokens=n + r["output"],
                details=details,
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
                    )
                },
            )
        )
    return (
        Path(__file__)
        .with_name("explorer.html")
        .read_text()
        .replace("__D3__", Path("bench/vendor/d3.min.js").read_text())
        .replace("__DATA__", json.dumps(traces).replace("<", "\\u003c"))
    )


def pack(check):
    names = """COMPACT.md CUE.md cue/summary.json PROTOCOL.md REPRODUCE.md card.html card.pdf card.png
    glyphwire-studies.pdf index.html linkedin.txt summary.json probe.jsonl wire.json""".split()
    for prefix in ("", "compact/", "cue/"):
        names.extend(prefix + f for f in ("grades.json", "model-0.jsonl", "model-1.jsonl"))
    items = {n: (OUT / n).read_bytes() for n in names}
    items["LICENSE"] = Path("LICENSE").read_bytes()
    for name in ("edits", "fallback"):
        for f in (OUT.parent / name / "licenses").glob("*.txt"):
            items[name + "/licenses/" + f.name] = f.read_bytes()
    for name in (
        "edits/NOTICES.md",
        "edits/reference.json",
        "edits/pins.json",
        "fallback/pins.json",
        "routing23/joint-fixtures.json",
    ):
        items[name] = (OUT.parent / name).read_bytes()
    archive = OUT / "glyphwire-24.zip"
    if check:
        with ZipFile(archive) as z:
            require(sorted(z.namelist()) == sorted(items), "members")
            for k, v in items.items():
                require(z.read(k) == v, k)
    else:
        with ZipFile(archive, "w") as z:
            for k, v in sorted(items.items()):
                z.writestr(ZipInfo(k), v, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    path = OUT / "index.html"
    if "--check" in sys.argv:
        require(path.read_text() == explorer(), "explorer")
        pack(True)
    elif "--pack" in sys.argv:
        pack(False)
    else:
        path.write_text(explorer())
