"""Test single-label proposals separately from the multi-label workload."""

import ast
import json

from ..focused.adapter import revision
from ..focused.preview import change, suggest
from ..focused.study import span
from .study import TASKS, project, snapshot

EXTRA = {
    "model_fields": [("pydantic/_model_construction.py", 544)],
    "torch": [("huggingface_hub/_torch.py", 369)],
}


def locate(text, line):
    (node,) = [
        n
        for n in ast.walk(ast.parse(text))
        if isinstance(n, ast.Call) and n.lineno == line and n.keywords
    ]
    return node


def audit():
    original = snapshot()
    rows = []
    for name, [(path, line)] in (TASKS | EXTRA).items():
        text = original[path]
        call = locate(text, line)
        (module,) = [
            n.module
            for n in ast.parse(text).body
            if isinstance(n, ast.ImportFrom)
            and n.level == 1
            and any(a.name == call.func.id for a in n.names)
        ]
        target = path.split("/")[0] + "/" + module + ".py"
        base = dict(path=path, line=line, kind="keyword", passed=False)

        def attempt(current, path=path, target=target, line=line, base=base):
            files = {path: current, target: original[target]}
            return suggest(base, files, revision(files), span(locate(current, line)))

        if name in TASKS and attempt(project(name, "auto").files[path]) is not None:
            raise ValueError("model case received deterministic answer")
        if attempt(text) is not None:
            raise ValueError("clean call changed")
        for i, k in enumerate(call.keywords):
            broken = change(text, k, "slot1")
            proposal = attempt(broken)
            restored = None
            if proposal:
                pos = locate(broken, line).keywords[i]
                restored = (
                    proposal["old"] == "slot1" and change(broken, pos, proposal["new"]) == text
                )
            rows.append(dict(task=name, slot=i + 1, restored=restored))
    return dict(
        live_abstentions=len(TASKS),
        clean_abstentions=len(TASKS) + len(EXTRA),
        mutations=len(rows),
        suggested=sum(r["restored"] is not None for r in rows),
        wrong=sum(r["restored"] is False for r in rows),
        rows=rows,
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
