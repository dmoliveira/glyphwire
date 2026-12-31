"""A closed file map and read-only SQLite queries on ephemeral fixtures."""

import sqlite3 as db
from contextlib import closing

from glyphwire._json import dump, load

from .project import HIDDEN, PUBLIC, REPORTS, SCHEMA, expected, fixture, project

FUNCTIONS = set(
    "abs avg coalesce count dense_rank first_value ifnull last_value max min nullif rank round row_number sum total".split()
)


def authorize(action, a, b, database, source):
    ok = (
        action == db.SQLITE_SELECT
        or (action == db.SQLITE_READ and a in {"customers", "orders"})
        or (action == db.SQLITE_FUNCTION and b in FUNCTIONS)
    )
    return db.SQLITE_OK if ok else db.SQLITE_DENY


def query(conn, sql):
    conn.set_progress_handler(lambda: 1, 100_000)
    try:
        cur = conn.execute(sql)
        if not cur.description:
            raise ValueError("Expected one SELECT")
        result = [[c[0] for c in cur.description], [list(r) for r in cur.fetchmany(33)]]
        text = dump(result)
        if len(text) > 2048:
            raise ValueError("Result too large")
        return load(text)
    except (db.Error, ValueError, TypeError, OverflowError, MemoryError) as exc:
        return {"error": str(exc)[:160]}


def check(files, seeds):
    rows = []
    for seed in seeds:
        customers, orders = fixture(seed)
        with closing(db.connect(":memory:")) as conn:
            conn.executescript(SCHEMA)
            conn.executemany("INSERT INTO customers VALUES (?,?)", customers)
            conn.executemany("INSERT INTO orders VALUES (?,?,?,?,?)", orders)
            conn.execute("PRAGMA temp_store=MEMORY")
            conn.execute("PRAGMA query_only=ON")
            for limit, n in [
                (db.SQLITE_LIMIT_LENGTH, 4096),
                (db.SQLITE_LIMIT_SQL_LENGTH, 2048),
                (db.SQLITE_LIMIT_COLUMN, 16),
                (db.SQLITE_LIMIT_EXPR_DEPTH, 30),
                (db.SQLITE_LIMIT_COMPOUND_SELECT, 4),
                (db.SQLITE_LIMIT_VDBE_OP, 5000),
                (db.SQLITE_LIMIT_ATTACHED, 0),
            ]:
                conn.setlimit(limit, n)
            conn.set_authorizer(authorize)
            for name, want in expected(customers, orders).items():
                actual = query(conn, files[f"reports/{name}.sql"])
                row = dict(fixture=seed, report=name, passed=dump(actual) == dump(want))
                if not row["passed"]:
                    row.update(expected=want, actual=actual)
                rows.append(row)
    return rows


def encode(rows, arm):
    if arm == "full":
        return dump(rows)
    if arm != "compact" or [(r["fixture"], r["report"]) for r in rows] != [
        (i, n) for i in PUBLIC for n in REPORTS
    ]:
        raise ValueError("expected complete public suite")
    failures = [r for r in rows if not r["passed"]]
    return dump(
        dict(fixtures=PUBLIC, reports=list(REPORTS), failures=failures, all_other_pairs="passed")
    )


class Workspace:
    def __init__(self, task, arm):
        self.files = project(task)
        self.target = f"reports/{task}.sql"
        self.arm = arm
        self.read = set()
        self.written = set()
        self.reproduced = False
        self.green = False

    def call(self, name, args):
        path = args.get("path")
        if name == "list_files" and not args:
            return dump(sorted(self.files))
        if name == "read_file" and set(args) == {"path"} and path in self.files:
            self.read.add(path)
            return self.files[path]
        if (
            name == "write_query"
            and set(args) == {"path", "sql"}
            and path in self.files
            and path != "schema.sql"
        ):
            sql = args["sql"]
            if not 0 < len(sql.encode()) <= 2048:
                return "Expected 1 to 2048 bytes"
            self.files[path] = sql
            self.written.add(path)
            self.green = False
            return "Saved"
        if name == "run_tests" and not args:
            rows = check(self.files, PUBLIC)
            self.green = all(r["passed"] for r in rows)
            if not self.written and not self.green:
                self.reproduced = True
            if self.arm == "source":
                return self.with_source(rows)
            return encode(rows, self.arm)
        return "Invalid arguments or path"

    def with_source(self, rows):
        """Include only the current files referenced by failed public checks."""
        payload = load(encode(rows, "compact"))
        sources = {}
        for failure in payload["failures"]:
            path = f"reports/{failure['report']}.sql"
            sources[path] = self.files[path]
        self.read.update(sources)
        return dump(payload | {"failing_files": sources}) if sources else dump(payload)

    def grade(self):
        hidden = check(self.files, HIDDEN)
        return dict(
            reproduced=self.reproduced,
            read=self.target in self.read,
            scoped=self.written == {self.target},
            green=self.green,
            hidden_failures=sum(not r["passed"] for r in hidden),
        )
