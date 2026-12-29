"""Frozen new cases for the optional trusted-source receipt, separate from inventory tuning."""

import copy
import random
from dataclasses import dataclass

SEEDS = (71129, 71143, 71147)
N = 400
EQUIVALENT = ("clean", "row_order", "key_order", "implied_query")
FAULTS = (
    "different_build",
    "different_question",
    "omit_row",
    "changed_detail",
    "changed_result",
    "revised_inventory",
    "moved_value",
    "extra_row",
    "wrong_type",
    "different_policy",
)
OUTSIDE = ("wrong_source", "false_host_intent")


@dataclass(frozen=True)
class Snapshot:
    name: str
    kind: str
    original: dict
    policy: dict
    packet: dict
    supplied: dict
    target: dict


def changes(size=N):
    for seed in SEEDS:
        for i in range(size):
            name = f"{seed}-{i:04}"
            rand = random.Random("change/1/" + name)
            version = rand.randrange(120000, 990000)
            total = rand.randrange(3, 18)
            events = rand.sample(range(10, 9999), total)
            if rand.getrandbits(1):
                events = [f"log-{k}" for k in events]
            records = [
                dict(
                    event=k,
                    run=version,
                    job=f"task-{j}",
                    core=True,
                    code=429 if j == 0 else 408 if j == 1 else 200,
                    detail={"time": rand.randrange(5, 9999), "message": "α | Ω"},
                )
                for j, k in enumerate(events)
            ]
            policy = {
                "index": "event",
                "expected": list(events),
                "scope": {"run": version},
                "query": {"select": "job", "where": {"core": True, "code": 429}},
            }
            original = {"complete": True, "rows": records, "query": policy["query"]}
            target = {"status": "answer", "value": "task-0"}
            for kind in (*EQUIVALENT, *FAULTS, *OUTSIDE):
                packet = copy.deepcopy(original)
                supplied = copy.deepcopy(policy)
                delivered = packet["rows"]
                if kind == "row_order":
                    delivered.reverse()
                    supplied["expected"].reverse()
                if kind == "key_order":
                    packet["rows"] = [dict(reversed(list(row.items()))) for row in records]
                    packet["query"] = {
                        "where": {"code": 429, "core": True},
                        "select": "job",
                        "optional": {},
                        "mode": "one",
                    }
                if kind == "implied_query":
                    del packet["query"]
                if kind == "different_build":
                    delivered[-1]["run"] += 1
                if kind == "different_question":
                    packet["query"]["where"]["code"] = 408
                if kind == "omit_row":
                    delivered.pop(0)
                if kind == "changed_detail":
                    delivered[-1]["detail"]["time"] += 1
                if kind in ("changed_result", "wrong_source"):
                    delivered[0]["code"] = 200
                if kind == "revised_inventory":
                    delivered.pop(0)
                    supplied["expected"].pop(0)
                if kind == "moved_value":
                    delivered[0]["code"], delivered[1]["code"] = 408, 429
                if kind == "extra_row":
                    delivered.append(delivered[-1].copy())
                if kind == "wrong_type":
                    delivered[-1]["core"] = 1
                if kind in ("different_policy", "false_host_intent"):
                    packet["query"]["where"]["code"] = 408
                    supplied["query"]["where"]["code"] = 408
                yield Snapshot(name, kind, original, policy, packet, supplied, target)
