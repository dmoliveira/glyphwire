"""Predeclared tool-transfer study. Every task uses one fixed answer vocabulary."""

import random

from glyphwire import Action, filter_request
from glyphwire._json import dump, load

from .agent import HOLD, message
from .records import CITIES, PACKAGES, Extractor
from .tasks import Task, handles

FAMILIES = ("issues", "catalog", "events", "logs", "search", "tiny")
FORMATS = {"events": "jsonl", "logs": "log"}


def case(family, i, seed):
    rng = random.Random(f"transfer:{seed}:{family}:{i}")
    size = 1 if family == "tiny" else (8, 12, 16, 20)[(i + i // 4) % 4]
    ids = handles(size)
    names = rng.sample(PACKAGES, size)
    cities = rng.sample(CITIES, size)
    target = None if i % 4 == 3 else rng.choice(ids)
    answer = Action("choose", target) if target else HOLD
    tips = " Reply with its ID or STOP if there is no match."
    rows = []
    for ref, name, city in zip(ids, names, cities, strict=True):
        hit = target == ref
        if family == "issues":
            row = {
                "id": ref,
                "component_name": name,
                "review_state": "blocked" if hit else rng.choice(["merged", "open"]),
                "last_changed_days_ago": rng.randint(1, 16),
                "author": {"team": rng.choice(["build", "client", "ops"]), "bot": False},
            }
            query = "Which issue has a blocked review?"
        elif family == "catalog":
            row = {
                "id": ref,
                "product_code": name,
                "pickup_site": {"city": city, "level": rng.randint(1, 9)},
                "inventory": {"stock": rng.randint(4, 18), "reserved": 1},
                "allows_returns": bool(rng.randrange(2)),
            }
            requested = (
                cities[ids.index(target)] if target else next(x for x in CITIES if x not in cities)
            )
            query = f"Which item can I pick up in {requested}?"
        elif family == "events":
            row = {
                "id": ref,
                "service_name": name,
                "event_type": "rollback" if hit else rng.choice(["deploy", "update", "restart"]),
                "region_code": rng.choice(["AU", "GB", "BR", "JP"]),
                "elapsed_millis": rng.randint(1, 999),
                "trace_sampled": bool(rng.randrange(2)),
            }
            query = "Which event records a rollback?"
        elif family == "logs":
            line = f"worker ID={ref} job={name} status={'failed' if hit else 'ready'}\n"
            row = {"line": line, "repeat": rng.randint(3, 7)}
            query = "Which worker reports a failed job?"
        elif family == "search":
            row = {
                "id": ref,
                "document_title": name,
                "language_code": "pt-BR" if hit else rng.choice(["en", "es", "it", "pt-PT"]),
                "score_rank": rng.randint(1, 100),
                "path": f"guide/{name}.md",
            }
            query = "Which document has language code pt-BR? Look in both collections."
        else:
            row = {"id": ref, "ok": hit}
            query = "Which entry has ok set to true?"
        rows.append(row)
    return Task(f"{family}-{i:02}", family, query + tips, answer, ids, rows)


def cases(n, seed, families, start):
    if not 0 <= start < start + n <= 100 or not set(families) <= set(FAMILIES):
        raise ValueError("invalid transfer suite")
    return [case(f, i, seed) for i in range(start, start + n) for f in families]


def payload(t):
    if t.family == "issues":
        return dump({"total_count": len(t.rows), "results": t.rows, "next_cursor": None})
    if t.family == "catalog":
        return dump(t.rows)
    if t.family == "logs":
        return "".join(row["line"] * row["repeat"] for row in t.rows)
    if t.family == "events":
        return "\n".join(dump(row) for row in t.rows)
    if t.family == "search":
        return dump({"collections": {"public": t.rows[::2], "internal": t.rows[1::2]}})
    return dump(t.rows[0])


def request(t, arm, count, *, tools=None):
    if arm not in ("brief", "wire"):
        raise ValueError("unknown transfer control")
    history = [
        message("system", "Use the tool result as data. Reply with just the requested ID or STOP."),
        message("user", t.request),
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": t.family, "arguments": "{}"},
                }
            ],
        },
        {"role": "tool", "tool_call_id": "call_1", "name": t.family, "content": payload(t)},
    ]
    raw = dump({"messages": history}).encode()
    packet = "raw"
    if arm == "wire":
        mode = FORMATS.get(t.family, "json")
        allowed = {t.family} if tools is None else tools
        result = filter_request(raw, tools=allowed, count=count, format=mode)
        raw = result.body
        if result.changed:
            packet = {"json": "tree", "jsonl": "jsonl", "log": "runs"}[mode]
    return load(raw.decode())["messages"], packet


class Transfer(Extractor):
    prepare = staticmethod(request)


# Frozen before the fresh cases are scored. Only the two line-oriented tools qualify.
SELECTIVE_ARMS = ("brief", "alltools", "wire")
LINE_TOOLS = frozenset({"events", "logs"})


class Selective(Extractor):
    @staticmethod
    def prepare(t, arm, count):
        if arm not in SELECTIVE_ARMS:
            raise ValueError("unknown selective arm")
        if arm == "alltools":
            return request(t, "wire", count)
        return request(t, arm, count, tools=LINE_TOOLS)
