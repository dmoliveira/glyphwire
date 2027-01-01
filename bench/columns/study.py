"""Does adding verified column names to compact failures reduce first-edit errors?"""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from random import Random

from glyphwire._json import dump, load

from ..agents.grid import pack
from ..agents.workspace import Workspace, query, restrict
from ..evidence.client import MODELS
from ..paths.study import run
from .projects import HIDDEN, PUBLIC, REPORTS, SCHEMA, TASKS, expected, files, fixture

ARMS = ("paths", "columns")


def schedule():
    rng = Random(184)
    tasks = []
    for j, table in enumerate(SCHEMA):
        group = [k for k, v in REPORTS[table].items() if v[-1] is not None]
        rng.shuffle(group)
        group.extend(k for k, v in REPORTS[table].items() if v[-1] is None)
        tasks.extend((task, (i + j) % 2) for i, task in enumerate(group))
    rng.shuffle(tasks)
    for i, (task, flip) in enumerate(tasks):
        for model in MODELS if i % 2 else MODELS[::-1]:
            order = ARMS if flip == (model == MODELS[0]) else ARMS[::-1]
            for pos, arm in enumerate(order):
                yield dict(task=task, model=model, arm=arm, pos=pos)


def columns(db, table):
    """Read the entire declared table from the runner's own database, never from candidate SQL."""
    if table not in SCHEMA:
        raise ValueError("unknown table")
    return [
        r[0] for r in db.execute("SELECT name FROM pragma_table_info(?) ORDER BY cid", (table,))
    ]


class Project(Workspace):
    def __init__(self, task, arm):
        if arm not in ARMS:
            raise ValueError("unknown arm")
        self.table = TASKS[task]
        self.reports = REPORTS[self.table]
        self.issue = self.reports[task][1]
        self.names = None
        self.setup(files(self.table, task), self.reports[task][0], arm)

    def tests(self, hidden):
        results = []
        for seed in HIDDEN if hidden else PUBLIC:
            rows = fixture(self.table, seed)
            with closing(sqlite3.connect(":memory:")) as db:
                db.executescript(SCHEMA[self.table])
                if not hidden:
                    names = columns(db, self.table)
                    if not names or self.names is not None and names != self.names:
                        raise ValueError("inconsistent schema")
                    self.names = names
                db.executemany(f"INSERT INTO {self.table} VALUES(?,?,?,?,?,?)", rows)
                restrict(db, {self.table})
                for name, (cols, want) in expected(self.table, rows).items():
                    actual = query(db, self.files[self.reports[name][0]])
                    ok = dump(actual) == dump([cols, want])
                    row = dict(fixture=seed, report=name, passed=ok)
                    if not ok:
                        row.update(expected=[cols, want], actual=actual)
                    results.append(row)
        return results

    def present(self, rows):
        payload = load(pack(rows, PUBLIC, list(self.reports)))
        if payload["failures"]:
            payload["failing_paths"] = list(
                dict.fromkeys(self.reports[f["report"]][0] for f in payload["failures"])
            )
            if self.arm == "columns":
                payload["columns"] = {self.table: self.names}
        return dump(payload)


if __name__ == "__main__":
    run(Path(sys.argv[1]), schedule(), Project)
