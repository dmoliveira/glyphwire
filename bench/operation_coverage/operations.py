"""Direct answers to typed queries over a pinned report. No free text routing."""

import json
from email.parser import BytesParser
from email.policy import default
from zipfile import ZipFile

from ..dispatch.study import PINS, ROOT, snapshot
from .corpus import OUT


def requirements():
    snapshot()
    metadata = {}
    for filename in PINS:
        with ZipFile(ROOT / filename) as z:
            (path,) = [p for p in z.namelist() if p.endswith(".dist-info/METADATA")]
            meta = BytesParser(policy=default).parsebytes(z.read(path))
            metadata[filename.split("-")[0]] = list(meta.get_all("Requires-Dist", []))
    return metadata


def imports(data):
    for p, v in data.items():
        for item in v["imports"]:
            yield p, item


def candidate(item):
    paths = item["candidates"]
    if len(paths) == 1 and not paths[0][0].endswith("/__init__.py"):
        return paths[0][0].split("/")[-1][:-3]


def summary(data, deps):
    items = list(imports(data))
    proposals = [(p, i) for p, i in items if candidate(i)]
    return dict(
        modules=len(data),
        changed=sum(r["changed"] for r in data.values()),
        eligible=sum(r["eligible"] for r in data.values()),
        imports=len(items),
        suggested=len(proposals),
        unexpected=[
            dict(
                caller=p,
                line=i["line"],
                name=i["name"],
                suggested=candidate(i),
                original=i["module"],
            )
            for p, i in proposals
            if candidate(i) != i["module"]
        ],
        diagnostics=sum(len(v["errors"]) for v in data.values()),
        files_with_errors=sum(bool(v["errors"]) for v in data.values()),
        requirements={p: len(v) for p, v in deps.items()},
    )


if __name__ == "__main__":
    print(
        json.dumps(summary(json.loads((OUT / "corpus.json").read_text()), requirements()), indent=2)
    )
