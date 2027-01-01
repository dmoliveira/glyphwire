"""Score only the selected upstream tests, ignoring user and project plugins."""

import json
import os
import subprocess as sp
import sys
from time import perf_counter

from .catalog import TASKS, WORK

RUNNER = """import json,pytest,sys
sys.path.insert(0,sys.argv[1])
class Results:
    def __init__(self):
        self.rows=[]
    def pytest_runtest_logreport(self,report):
        if report.when=="call" or report.failed or report.skipped:
            self.rows.append([report.nodeid.split("test_public.py::",1)[-1],report.outcome])
r=Results()
code=pytest.main(["--rootdir=.","test_public.py","-k",sys.argv[2],"-q","--tb=no","--disable-warnings","-p","no:cacheprovider","--color=no"],plugins=[r])
print(json.dumps([int(code),r.rows]))
"""


def run(path, task):
    before = perf_counter()
    p = sp.run(
        [sys.executable, "-I", "-B", "-c", RUNNER, str(path.resolve()), TASKS[task][-1]],
        cwd=path,
        capture_output=True,
        text=True,
        timeout=30,
        env=dict(PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", LANG="C.UTF-8", PATH=os.defpath),
    )
    if p.returncode:
        raise ValueError(p.stderr[:500])
    status, rows = json.loads(p.stdout.splitlines()[-1])
    if status not in (0, 1) or not rows or any(r[1] not in ("passed", "failed") for r in rows):
        raise ValueError((task, status, p.stdout[:750]))
    return dict(
        tests=len(rows),
        failed=[k for k, v in rows if v == "failed"],
        names=[k for k, v in rows],
        seconds=round(perf_counter() - before, 6),
    )


def preflight():
    result = {}
    for key in TASKS:
        a, b = [run(WORK / d / key, key) for d in ("base", "fixed")]
        print(key, a["tests"], len(a["failed"]), len(b["failed"]), flush=True)
        if not a["failed"] or b["failed"] or a["names"] != b["names"]:
            raise ValueError("upstream evidence failed")
        result[key] = dict(tests=a["names"], before=a["failed"], after=b["failed"])
    return result


if __name__ == "__main__":
    (WORK / "preflight.json").write_text(json.dumps(preflight(), indent=2) + "\n")
