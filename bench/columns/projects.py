"""Fresh SQLite fixtures with independent, typed Python oracles."""

from collections import Counter
from random import Random

from ..paths.projects import HIDDEN, PUBLIC

__all__ = ["PUBLIC", "HIDDEN", "SCHEMA", "REPORTS", "TASKS", "files", "fixture", "expected"]

SCHEMA = {
    "parcels": """CREATE TABLE parcels(id INTEGER PRIMARY KEY, hub_code TEXT NOT NULL,
    shipped_day INTEGER NOT NULL, arrived_day INTEGER, weight_g INTEGER NOT NULL,
    voided INTEGER NOT NULL);
-- voided=1 means cancelled. NULL arrival means in transit.
""",
    "tickets": """CREATE TABLE tickets(id INTEGER PRIMARY KEY, screening_ref INTEGER NOT NULL,
    seat_no INTEGER NOT NULL, paid_cents INTEGER NOT NULL, refund_cents INTEGER NOT NULL,
    scanned INTEGER NOT NULL);
-- scanned=1 means admitted. Each row is one ticket sale.
""",
}

# path, issue, correct SQL, injected defect, column absent from the broken query
REPORTS = {
    "parcels": {
        "transit": (
            "delivery/outstanding.sql",
            "Return id of every parcel still in transit, excluding cancelled parcels. Order by id.",
            "SELECT id FROM parcels WHERE arrived_day IS NULL AND voided=0 ORDER BY id",
            (" AND voided=0", ""),
            "voided",
        ),
        "loads": (
            "dispatch/busy.sql",
            "Find dispatch days with parcels from at least two different hubs. Include all parcels, even cancellations. Return shipped_day once in ascending order.",
            "SELECT shipped_day FROM parcels GROUP BY shipped_day HAVING COUNT(DISTINCT hub_code)>=2 ORDER BY shipped_day",
            ("DISTINCT hub_code", "*"),
            "hub_code",
        ),
        "express": (
            "delivery/same_day.sql",
            "Return id for every parcel that arrived on its shipping day. Sort by id. Include all records regardless of cancellation.",
            "SELECT id FROM parcels WHERE arrived_day=shipped_day ORDER BY id",
            ("=shipped_day", " IS NOT NULL"),
            "shipped_day",
        ),
        "heavy": (
            "dispatch/heavy.sql",
            "List id and weight_g for parcels weighing at least 1000 grams, heaviest first, then ascending id. Include cancelled parcels.",
            "SELECT id, weight_g FROM parcels WHERE weight_g>=1000 ORDER BY weight_g DESC, id",
            (">=1000", ">1000"),
            None,
        ),
    },
    "tickets": {
        "revenue": (
            "sales/net.sql",
            "Return a single column net with total cents collected after subtracting refunds on all tickets. Return zero on empty input.",
            "SELECT COALESCE(SUM(paid_cents-refund_cents),0) AS net FROM tickets",
            ("-refund_cents", ""),
            "refund_cents",
        ),
        "conflicts": (
            "floor/double.sql",
            "List the id of each ticket that shares a seat number with another ticket for the same screening. Include all sales. Order by id.",
            "SELECT a.id FROM tickets a WHERE EXISTS (SELECT 1 FROM tickets b WHERE a.id<>b.id AND a.seat_no=b.seat_no AND a.screening_ref=b.screening_ref) ORDER BY a.id",
            (" AND a.screening_ref=b.screening_ref", ""),
            "screening_ref",
        ),
        "noshow": (
            "floor/unused.sql",
            "Return id of every paid ticket that was never scanned. Require a positive original payment, regardless of refunds. Order by id.",
            "SELECT id FROM tickets WHERE paid_cents>0 AND scanned=0 ORDER BY id",
            (" AND scanned=0", ""),
            "scanned",
        ),
        "discount": (
            "sales/cheapest.sql",
            "List all ticket ids tied for the lowest original payment, including free tickets, sorted by id. Return only id.",
            "SELECT id FROM tickets WHERE paid_cents=(SELECT MIN(paid_cents) FROM tickets) ORDER BY id",
            ("MIN(", "MAX("),
            None,
        ),
    },
}
TASKS = {name: table for table, items in REPORTS.items() for name in items}


def files(table, task=None):
    return {"schema.sql": SCHEMA[table]} | {
        path: (sql.replace(*bug) if name == task else sql) + ";\n"
        for name, (path, _, sql, bug, _) in REPORTS[table].items()
    }


def fixture(table, seed):
    rng = Random(7162 + seed)
    if seed == 101:
        return []
    if seed == 1:
        if table == "parcels":
            return [
                (1, "W", 2, None, 1000, 1),
                (2, "W", 2, 3, 900, 0),
                (3, "N", 3, 3, 1000, 0),
                (4, "E", 3, None, 2100, 0),
            ]
        return [
            (1, 7, 3, 500, 100, 1),
            (2, 8, 3, 500, 0, 0),
            (3, 8, 1, 0, 0, 1),
            (4, 8, 1, 0, 0, 0),
        ]
    rows = []
    for i in range(1, rng.randint(6, 15)):
        if table == "parcels":
            day = rng.randint(1, 5)
            rows.append(
                (
                    i,
                    rng.choice("NEW"),
                    day,
                    rng.choice([None, None, day, day + 1, day + 3]),
                    rng.choice([250, 650, 1000, 1100, 1700]),
                    rng.randrange(2),
                )
            )
        else:
            paid = rng.choice([0, 300, 400, 600, 1000])
            rows.append(
                (
                    i,
                    rng.randint(1, 4),
                    rng.randint(1, 5),
                    paid,
                    rng.choice([0, 0, paid, paid // 2]),
                    rng.randrange(2),
                )
            )
    return rows


def expected(table, rows):
    if table == "parcels":
        days = sorted({r[2] for r in rows})
        return {
            "transit": (
                ["id"],
                [[i] for i, _, _, end, _, void in rows if end is None and not void],
            ),
            "loads": (
                ["shipped_day"],
                [[d] for d in days if len({r[1] for r in rows if r[2] == d}) >= 2],
            ),
            "express": (["id"], [[i] for i, _, day, end, _, _ in rows if day == end]),
            "heavy": (
                ["id", "weight_g"],
                sorted([[r[0], r[4]] for r in rows if r[4] >= 1000], key=lambda r: (-r[1], r[0])),
            ),
        }
    counts = Counter((r[1], r[2]) for r in rows)
    cheapest = min((r[3] for r in rows), default=None)
    return {
        "revenue": (["net"], [[sum(r[3] - r[4] for r in rows)]]),
        "conflicts": (["id"], [[r[0]] for r in rows if counts[r[1], r[2]] > 1]),
        "noshow": (["id"], [[r[0]] for r in rows if r[3] > 0 and not r[5]]),
        "discount": (["id"], [[r[0]] for r in rows if r[3] == cheapest]),
    }
