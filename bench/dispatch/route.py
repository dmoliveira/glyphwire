"""Opt-in local routing demo. Accept only authorized two-file diagnostic packets."""

import argparse
import ast
import json
import sys

from ..focused.adapter import attach, revision
from ..focused.preview import suggest
from ..focused.study import span
from ..imports.study import hint
from .study import POLICY


def route(model, result, files, version, location):
    """Return a proposal or an observation. A miss preserves the failure."""

    def unchanged():
        return dict(mode="unchanged", result=result)

    focused = attach(result, files, version, location)
    if focused is result:
        return unchanged()
    proposal = suggest(result, files, version, location)
    if proposal:
        return dict(mode="preview", result=result, proposal=proposal)
    if model not in POLICY:
        return unchanged()
    if POLICY[model] == "keys":
        return dict(mode="keys", result=focused)
    signature = hint(files, result["path"], result["line"])
    if not signature or "signature" in result:
        return unchanged()
    return dict(mode="auto", result=result | dict(signature=signature))


def example(model, single=False):
    caller = (
        "from .api import draw\ndraw(row, slot1=color, "
        + ("width" if single else "slot2")
        + "=n)\n"
    )
    files = {"app/main.py": caller, "app/api.py": "def draw(row, *, color, width): pass"}
    return dict(
        model=model,
        result=dict(kind="keyword", passed=False, path="app/main.py", line=2),
        files=files,
        version=revision(files),
        location=span(ast.parse(caller).body[1].value),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--example", choices=POLICY)
    parser.add_argument("--single", action="store_true")
    args = parser.parse_args()
    if args.example:
        payload = example(args.example, args.single)
    else:
        raw = sys.stdin.buffer.read(512001)
        if len(raw) > 512000:
            parser.error("packet too large")
        payload = json.loads(raw)
    print(json.dumps(route(**payload)))
