"""A miniature reporting project with seeded mistakes and independent Python oracles."""

from collections import Counter
from random import Random

SCHEMA = """CREATE TABLE customers(id INTEGER PRIMARY KEY, region TEXT NOT NULL);
CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
 day INTEGER NOT NULL, status TEXT NOT NULL, cents INTEGER NOT NULL);
-- status is paid, pending or cancelled. day is an integer day number.
"""
PAID = "FROM orders WHERE status='paid'"
REPORTS = {
    "activity": (
        "Show every customer's paid order count, including customers with none. Return customer_id and paid_count by ascending customer_id.",
        """SELECT c.id AS customer_id, COUNT(o.id) AS paid_count
FROM customers c LEFT JOIN orders o ON c.id=o.customer_id AND o.status='paid'
GROUP BY c.id ORDER BY c.id""",
        ("COUNT(o.id)", "COUNT(*)"),
    ),
    "loyalty": (
        "List only customers with paid orders on at least two distinct days. Return customer_id and the number of distinct paid days as days, by ascending customer_id.",
        f"""SELECT customer_id, COUNT(DISTINCT day) AS days {PAID}
GROUP BY customer_id HAVING COUNT(DISTINCT day)>=2 ORDER BY customer_id""",
        ("DISTINCT day", "day"),
    ),
    "leaders": (
        "Show up to two customers with the highest total paid spend. Include only customers with paid orders. Return customer_id and spend, descending spend then ascending customer_id for ties.",
        f"""SELECT customer_id, SUM(cents) AS spend {PAID}
GROUP BY customer_id ORDER BY spend DESC, customer_id ASC LIMIT 2""",
        ("SUM(cents)", "MAX(cents)"),
    ),
    "daily": (
        "For days with paid orders, report day and revenue (sum of paid cents, including equal amounts) by ascending day.",
        f"SELECT day, SUM(cents) AS revenue {PAID} GROUP BY day ORDER BY day",
        ("SUM(cents)", "SUM(DISTINCT cents)"),
    ),
    "recency": (
        "Find each paying customer's latest paid order by greatest day then greatest order id. Return customer_id and order_id by ascending customer_id.",
        f"""WITH ranked AS (SELECT customer_id, id, ROW_NUMBER() OVER
(PARTITION BY customer_id ORDER BY day DESC, id DESC) AS n {PAID})
SELECT customer_id, id AS order_id FROM ranked WHERE n=1 ORDER BY customer_id""",
        ("day DESC, id DESC", "id DESC"),
    ),
    "prospects": (
        "List only customers who have never had a paid order. Return customer_id by ascending customer_id.",
        f"SELECT id AS customer_id FROM customers WHERE id NOT IN (SELECT customer_id {PAID}) ORDER BY id",
        (PAID, "FROM orders"),
    ),
    "territories": (
        "For each region with paid orders, count distinct paying customers. Return region and buyers by ascending region.",
        """SELECT region, COUNT(DISTINCT c.id) AS buyers
FROM customers c JOIN orders o ON c.id=o.customer_id
WHERE o.status='paid' GROUP BY region ORDER BY region""",
        ("DISTINCT c.id", "c.id"),
    ),
    "ledger": (
        "For each paid order, compute running spend per customer through that order in day then order id order. Return order_id and balance sorted by ascending order_id.",
        f"""SELECT id AS order_id, SUM(cents) OVER
(PARTITION BY customer_id ORDER BY day, id ROWS UNBOUNDED PRECEDING) AS balance
{PAID} ORDER BY id""",
        ("day, id ROWS UNBOUNDED PRECEDING", "day"),
    ),
}
PUBLIC = (1, 2, 3, 4)
HIDDEN = tuple(range(101, 113))


def project(task):
    return {"schema.sql": SCHEMA} | {
        f"reports/{name}.sql": (sql.replace(*change) if name == task else sql) + ";\n"
        for name, (_, sql, change) in REPORTS.items()
    }


def fixture(seed):
    rng = Random(seed)
    customers = [(i, rng.choice(["NE", "SW", "NW"])) for i in range(1, 7)]
    if seed == 1:
        return customers, [
            (1, 1, 3, "paid", 300),
            (2, 1, 3, "paid", 300),
            (3, 2, 2, "paid", 500),
            (4, 3, 2, "paid", 400),
            (5, 3, 1, "paid", 100),
            (6, 4, 3, "pending", 200),
            (7, 1, 2, "cancelled", 700),
        ]
    if seed == 101:
        return customers, []
    if seed == 102:
        return customers, [(7, 3, 1, "pending", 20), (9, 2, 3, "cancelled", 300)]
    return customers, [
        (
            i * 3,
            rng.randint(1, 5),
            rng.randint(1, 4),
            rng.choice(["paid"] * 3 + ["cancelled", "pending"]),
            rng.randrange(0, 501, 100),
        )
        for i in range(1, 17)
    ]


def expected(customers, orders):
    counts, spend, daily = Counter(), Counter(), Counter()
    days = {i: set() for i, _ in customers}
    latest, ledger = {}, {}
    for order, c, day, status, cents in sorted(orders, key=lambda r: (r[2], r[0])):
        if status == "paid":
            counts[c] += 1
            spend[c] += cents
            days[c].add(day)
            daily[day] += cents
            latest[c] = order
            ledger[order] = spend[c]
    regions = Counter(r for c, r in customers if counts[c])
    data = {
        "activity": ("customer_id paid_count", [(c, counts[c]) for c, _ in customers]),
        "loyalty": ("customer_id days", [(c, len(d)) for c, d in days.items() if len(d) >= 2]),
        "leaders": ("customer_id spend", sorted(spend.items(), key=lambda x: (-x[1], x[0]))[:2]),
        "daily": ("day revenue", sorted(daily.items())),
        "recency": ("customer_id order_id", sorted(latest.items())),
        "prospects": ("customer_id", [(c,) for c, _ in customers if not counts[c]]),
        "territories": ("region buyers", sorted(regions.items())),
        "ledger": ("order_id balance", sorted(ledger.items())),
    }
    return {k: [columns.split(), [list(r) for r in rows]] for k, (columns, rows) in data.items()}
