"""Two fresh reporting projects. Python computes all expected rows independently."""

from collections import defaultdict
from random import Random

PUBLIC = tuple(range(1, 9))
HIDDEN = tuple(range(101, 113))
SCHEMA = {
    "library": """CREATE TABLE loans(id INTEGER PRIMARY KEY, book INTEGER NOT NULL,
    start INTEGER NOT NULL, due INTEGER NOT NULL, returned INTEGER);
-- Integer days. NULL returned means still out. Audit day is 20.
""",
    "weather": """CREATE TABLE readings(id INTEGER PRIMARY KEY, station INTEGER NOT NULL,
    hour INTEGER NOT NULL, temp INTEGER, valid INTEGER NOT NULL);
-- Temperature in whole degrees C. valid is 0 or 1. NULL means missing.
""",
}
# Each row names a path, the contract, a correct query and the injected substitution.
REPORTS = {
    "library": {
        "fines": (
            "audit/overdue.sql",
            "List overdue loans with id and positive days_late as of day 20. Use actual return day for returned loans and 20 for outstanding loans. Sort by id.",
            "SELECT id, COALESCE(returned,20)-due AS days_late FROM loans WHERE COALESCE(returned,20)>due ORDER BY id",
            ("COALESCE(returned,20)", "returned"),
        ),
        "occupancy": (
            "catalog/in_use.sql",
            "Which books were checked out at the start of day 10? Include starts on day 10, exclude returns on day 10. A NULL return means still out. Return book once per book in ascending order.",
            "SELECT DISTINCT book FROM loans WHERE start<=10 AND (returned IS NULL OR returned>10) ORDER BY book",
            ("returned>10", "returned>=10"),
        ),
        "renewals": (
            "audit/quick_turn.sql",
            "Find loans starting the same day another loan of that book was returned. Return the new loan id once, sorted by id.",
            "SELECT n.id FROM loans n WHERE EXISTS (SELECT 1 FROM loans p WHERE p.book=n.book AND p.returned=n.start AND p.id<>n.id) ORDER BY n.id",
            ("p.book=n.book AND ", ""),
        ),
        "inventory": (
            "catalog/titles.sql",
            None,
            "SELECT DISTINCT book FROM loans ORDER BY book",
            None,
        ),
    },
    "weather": {
        "freeze": (
            "metrics/cold.sql",
            "Count valid readings at or below 0 degrees for every station, including stations with none. Ignore missing temperatures. Return station and freezes ordered by station.",
            "SELECT station, SUM(CASE WHEN valid=1 AND temp<=0 THEN 1 ELSE 0 END) AS freezes FROM readings GROUP BY station ORDER BY station",
            ("temp<=0", "temp<0"),
        ),
        "spread": (
            "metrics/range.sql",
            "For stations with at least two valid nonmissing temperatures, return station and span (maximum minus minimum of those temperatures). Sort by station.",
            "SELECT station, MAX(temp)-MIN(temp) AS span FROM readings WHERE valid=1 GROUP BY station HAVING COUNT(temp)>=2 ORDER BY station",
            ("COUNT(temp)", "COUNT(*)"),
        ),
        "peaks": (
            "daily/highs.sql",
            "List every reading tied for the highest temperature at its own station. Exclude invalid and missing temperatures. Return id in ascending order.",
            "SELECT r.id FROM readings r WHERE r.valid=1 AND r.temp=(SELECT MAX(t.temp) FROM readings t WHERE t.valid=1 AND t.station=r.station) ORDER BY r.id",
            (" AND t.station=r.station", ""),
        ),
        "coverage": (
            "daily/hours.sql",
            None,
            "SELECT DISTINCT hour FROM readings ORDER BY hour",
            None,
        ),
    },
}
TASKS = {k: p for p, items in REPORTS.items() for k, v in items.items() if v[1]}


def files(project, task=None):
    result = {"schema.sql": SCHEMA[project]}
    for name, (path, _, sql, change) in REPORTS[project].items():
        result[path] = (sql.replace(*change) if task == name else sql) + ";\n"
    return result


def fixture(project, seed):
    rng = Random(seed)
    if seed == 101:
        return []
    if project == "library":
        if seed == 1:
            return [(1, 1, 4, 8, 10), (2, 2, 10, 12, None), (3, 3, 3, 9, 7), (4, 3, 7, 14, 15)]
        rows = []
        for book in range(1, 5):
            start = rng.randint(1, 9)
            while start <= 17:
                due = start + rng.randint(2, 9)
                end = start + rng.randint(1, 8)
                back = None if end > 20 or rng.random() < 0.2 else end
                rows.append((len(rows) + 1, book, start, due, back))
                if back is None:
                    break
                start = back + rng.randint(0, 3)
        return rows
    if seed == 1:
        return [
            (1, 1, 1, 0, 1),
            (2, 1, 2, None, 1),
            (3, 2, 1, 5, 1),
            (4, 2, 2, 5, 1),
            (5, 2, 3, 9, 0),
        ]
    return [
        (
            i,
            (i - 1) % 4 + 1,
            (i - 1) // 4,
            rng.choice([None, -3, 0, 1, 3]),
            rng.choice([0, 1, 1, 1]),
        )
        for i in range(1, rng.randint(6, 17))
    ]


def expected(project, rows):
    if project == "library":
        returned = {(book, end) for _, book, _, _, end in rows}
        occupied = {
            book for _, book, start, _, end in rows if start <= 10 and (end is None or end > 10)
        }
        return {
            "fines": (
                ["id", "days_late"],
                [[i, (end or 20) - due] for i, _, _, due, end in rows if (end or 20) > due],
            ),
            "occupancy": (["book"], [[b] for b in sorted(occupied)]),
            "renewals": (["id"], [[i] for i, b, start, _, _ in rows if (b, start) in returned]),
            "inventory": (["book"], [[b] for b in sorted({r[1] for r in rows})]),
        }
    good = defaultdict(list)
    for _, station, _, temp, valid in rows:
        if valid and temp is not None:
            good[station].append(temp)
    stations = sorted({r[1] for r in rows})
    return {
        "freeze": (["station", "freezes"], [[s, sum(t <= 0 for t in good[s])] for s in stations]),
        "spread": (
            ["station", "span"],
            [[s, max(good[s]) - min(good[s])] for s in stations if len(good[s]) >= 2],
        ),
        "peaks": (
            ["id"],
            [[i] for i, s, _, t, v in rows if v and t is not None and t == max(good[s])],
        ),
        "coverage": (["hour"], [[h] for h in sorted({r[2] for r in rows})]),
    }
