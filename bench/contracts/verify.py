"""Independent no-emit checks. No imported model code is executed."""

import json
import subprocess
import sys
from pathlib import Path

from .projects import TASKS
from .report import OUT, read_archive


def typescript(cases):
    cmd = ["node", str(Path(__file__).with_name("verify.cjs"))]
    proc = subprocess.run(cmd, input=json.dumps(cases), text=True, capture_output=True, timeout=45)
    if proc.returncode:
        raise RuntimeError(proc.stderr[:1000])
    data = json.loads(proc.stdout)
    if [r["id"] for r in data["results"]] != [c["id"] for c in cases]:
        raise ValueError("incomplete compiler results")
    return data


def verify(rows):
    cases = []
    expected = {}
    py = 0
    for i, r in enumerate(rows, 1):
        task = TASKS[r["task"]]
        for j, edit in enumerate(r["edits"], 1):
            path, files = task.files(edit["expression"])
            if task.language == "python":
                if edit["valid"]:
                    compile(files[path], path, "exec")
                    py += 1
            else:
                key = f"{i}.{j}"
                expected[key] = edit["valid"]
                cases.append(dict(id=key, files=files))
    ts = typescript(cases)
    differences = [r["id"] for r in ts["results"] if expected[r["id"]] != (not r["errors"])]
    return dict(python_valid_edits_compiled=py, typescript=ts, typescript_disagreements=differences)


if __name__ == "__main__":
    _, rows = read_archive(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "trials.jsonl")
    result = verify(rows)
    print(json.dumps(result, indent=2))
    if result["typescript_disagreements"]:
        raise SystemExit("Review compiler disagreement")
