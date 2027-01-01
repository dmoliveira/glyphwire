"""Compare full, path-only and source replies on a balanced set of new tasks."""

import sqlite3
import sys
from contextlib import closing
from itertools import permutations
from pathlib import Path
from random import Random

from glyphwire._json import dump, load

from ..agents.grid import pack
from ..agents.study import collect
from ..agents.workspace import Workspace, query, restrict
from ..evidence.client import MODELS, connected
from .projects import HIDDEN, PUBLIC, REPORTS, SCHEMA, TASKS, expected, files, fixture

ARMS = ("full", "paths", "source")


def schedule():
    rng = Random(8173)
    orders = list(permutations(ARMS))
    tasks = list(TASKS)
    rng.shuffle(tasks)
    rng.shuffle(orders)
    for i, task in enumerate(tasks):
        for model in MODELS if i % 2 else MODELS[::-1]:
            order = orders[i] if model == MODELS[0] else orders[i][::-1]
            for pos, arm in enumerate(order):
                yield dict(task=task, model=model, arm=arm, pos=pos)


class Project(Workspace):
    def __init__(self, task, arm):
        self.project = TASKS[task]
        self.reports = REPORTS[self.project]
        self.issue = self.reports[task][1]
        self.setup(files(self.project, task), self.reports[task][0], arm)

    def tests(self, hidden):
        table = "loans" if self.project == "library" else "readings"
        results = []
        for seed in HIDDEN if hidden else PUBLIC:
            rows = fixture(self.project, seed)
            with closing(sqlite3.connect(":memory:")) as db:
                db.executescript(SCHEMA[self.project])
                db.executemany(f"INSERT INTO {table} VALUES(?,?,?,?,?)", rows)
                restrict(db, {table})
                for report, (columns, want) in expected(self.project, rows).items():
                    actual = query(db, self.files[self.reports[report][0]])
                    ok = dump(actual) == dump([columns, want])
                    row = dict(fixture=seed, report=report, passed=ok)
                    if not ok:
                        row.update(expected=[columns, want], actual=actual)
                    results.append(row)
        return results

    def present(self, rows):
        if self.arm == "full":
            return dump(rows)
        payload = load(pack(rows, PUBLIC, list(self.reports)))
        paths = list(dict.fromkeys(self.reports[f["report"]][0] for f in payload["failures"]))
        if paths:
            if self.arm == "paths":
                payload["failing_paths"] = paths
            elif self.arm == "source":
                payload["failing_files"] = {p: self.files[p] for p in paths}
                self.read.update(paths)
            else:
                raise ValueError("unknown arm")
        return dump(payload)


def main(path):
    run(path, schedule(), Project)


def run(path, plans, project):
    plans = list(plans)
    done = [load(line) for line in path.read_text().splitlines()] if path.exists() else []
    if len(done) > len(plans) or any(
        not p.items() <= r.items() for p, r in zip(plans, done, strict=False)
    ):
        raise ValueError("unexpected schedule")
    with connected() as client, path.open("a") as stream:
        for i, plan in enumerate(plans[len(done) :], len(done) + 1):
            ws = project(plan["task"], plan["arm"])
            row = collect(client, plan, ws, ws.issue)
            print(dump(row), file=stream, flush=True)
            print(i, plan, row["seconds"], row["calls"], len(row["steps"]), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
