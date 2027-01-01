"""Self-contained examples. No dependency downloads, model calls or file writes."""

import ast
import json

from ..focused.adapter import revision
from ..focused.study import span
from .resolve import resolve


def example(required):
    source = "from .api import draw\ndraw(row, slot1=ink)"
    default = "" if required else "=None"
    files = {
        "app/main.py": source,
        "app/api.py": f"def draw(row, *, color{default}, width=1): pass",
    }
    result = dict(
        operation="restore_labels", kind="keyword", path="app/main.py", line=2, passed=False
    )
    return resolve(
        result=result,
        files=files,
        version=revision(files),
        location=span(ast.parse(source).body[1].value),
    )


if __name__ == "__main__":
    for required in (True, False):
        print(json.dumps(dict(color_required=required, repair=example(required))))
