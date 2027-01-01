"""Build a standalone D3 comparison from the verified summary."""

from pathlib import Path

from glyphwire._json import dump, load

from .report import OUT
from .study import TASKS


def render(report):
    here = Path(__file__)
    payload = dict(tasks=TASKS, policy=report["policy"], trials=report["trials"])
    return (
        here.with_name("explorer.html")
        .read_text()
        .replace("__D3__", (here.parents[1] / "vendor/d3.min.js").read_text())
        .replace("__DATA__", dump(payload).replace("<", r"\u003c"))
    )


if __name__ == "__main__":
    (OUT / "index.html").write_text(render(load((OUT / "summary.json").read_text())))
