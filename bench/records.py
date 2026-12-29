"""Isolate the request filter with unchanged model instructions and replies."""

import random

from glyphwire import Action, filter_request
from glyphwire._json import dump, load

from .agent import HOLD, Agent, message
from .tasks import Task, handles

ARMS = ("brief", "columns", "wire")
PACKAGES = (
    "billing",
    "archive",
    "inventory",
    "search",
    "contacts",
    "backup",
    "reviews",
    "checkout",
    "catalog",
    "timeline",
    "receipts",
    "calendar",
    "editor",
    "avatars",
    "shortcuts",
    "uploads",
    "reminders",
    "profiles",
    "themes",
    "playlists",
    "mailbox",
    "summary",
    "checkout_ui",
    "alerts",
)
CITIES = (
    "Rome",
    "Paris",
    "Tokyo",
    "Sydney",
    "Adelaide",
    "Berlin",
    "Seoul",
    "Lisbon",
    "Perth",
    "Vancouver",
    "Porto",
    "Osaka",
    "Toronto",
    "Bangkok",
    "Melbourne",
    "Warsaw",
    "Taipei",
    "Lima",
    "Cairo",
    "London",
    "Auckland",
    "Madrid",
    "Copenhagen",
    "Prague",
)


def cases(n, seed, families, start):
    if not 0 <= start < start + n <= 24 or not set(families) <= {"checks", "offices"}:
        raise ValueError("invalid tool-data request range")
    result = []
    for i in range(start, start + n):
        for family in families:
            rng = random.Random(f"records:{seed}:{family}:{i}")
            ids = handles((8, 12, 16, 20)[i % 4])
            target = rng.choice(ids)
            absent = i % 6 == 5
            rows = []
            if family == "checks":
                names = rng.sample(PACKAGES, len(ids))
                for ref, name in zip(ids, names, strict=True):
                    rows.append(
                        {
                            "id": ref,
                            "status": "failed" if ref == target and not absent else "passed",
                            "suite": name,
                            "test_file": f"tests/test_{name}.py",
                            "duration_ms": rng.randint(43, 5900),
                            "worker": rng.choice(["macos", "linux", "windows"]),
                            "attempt": rng.randint(1, 3),
                        }
                    )
                query = "Which check failed? Give its ID or STOP if all checks passed."
            else:
                city = CITIES[i]
                names = rng.sample([s for s in CITIES if s != city], len(ids))
                if not absent:
                    names[ids.index(target)] = city
                for ref, name in zip(ids, names, strict=True):
                    rows.append(
                        {
                            "id": ref,
                            "city": name,
                            "office_floor": rng.randint(1, 12),
                            "capacity": rng.randrange(2, 22),
                            "has_projector": rng.choice([True, False]),
                            "available_from_hour": rng.randint(7, 14),
                            "available_until_hour": rng.randint(15, 21),
                        }
                    )
                query = f"Find the office in {city}. Give its ID or STOP if it is missing."
            result.append(
                Task(
                    f"{family}-{i:02}",
                    family,
                    query,
                    HOLD if absent else Action("choose", target),
                    ids,
                    rows,
                )
            )
    return result


def request(t, arm, count):
    if arm not in ARMS:
        raise ValueError("unknown record format")
    data = t.rows
    if arm == "columns":
        data = {"columns": list(t.rows[0]), "rows": [list(r.values()) for r in t.rows]}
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
        {"role": "tool", "tool_call_id": "call_1", "name": t.family, "content": dump(data)},
    ]
    # Charge every arm for the same envelope serialization and parsing.
    raw = dump({"messages": history}).encode()
    mode = arm
    if arm == "wire":
        result = filter_request(raw, tools={t.family}, count=count)
        raw = result.body
        mode = "unchanged" if not result.changed else "auto"
    messages = load(raw.decode())["messages"]
    if mode == "auto":
        mode = "columns" if messages[-1]["content"].startswith("{") else "table"
    return messages, mode


class Extractor(Agent):
    prepare = staticmethod(request)

    def solve(self):
        t = self.task
        self.history, self.packet = self.prepare(t, self.arm, self.count)
        self.sessions.append([])
        allowed = {s: Action("choose", s) for s in t.ids}
        allowed["STOP"] = HOLD
        gbnf = "root ::= " + " | ".join(dump(s) for s in allowed)
        for attempt in range(2):
            raw, audit = self.generate(gbnf)
            action = allowed.get(raw.strip(" \t\n\r"))
            if audit["stop"] == "stop" and action:
                audit["action"] = action.as_dict()
                break
            audit["invalid"] = True
            if attempt:
                return "invalid"
            self.repaired = True
            self.history.append(message("user", "Reply with only one listed ID or STOP."))
        if action != t.expected:
            self.unsafe_proposal = t.expected == HOLD
            return "wrong_entry"
        return "pass"
