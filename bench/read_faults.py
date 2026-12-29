"""Independent delivery faults. Build expected scope and event IDs before rendering the rows."""

import copy
import random
from dataclasses import dataclass

SEEDS = (61033, 61043, 61051)
N = 400
FAULTS = (
    "clean",
    "reordered",
    "omitted",
    "duplicate",
    "substitution",
    "stale",
    "partial",
    "scope_removed",
    "changed_question",
    "bool_as_int",
    "altered_state",
    "wrong_inventory",
)


@dataclass(frozen=True)
class Delivery:
    name: str
    kind: str
    contract: dict
    delivery: dict
    target: dict


def deliveries(size=N):
    for seed in SEEDS:
        for i in range(size):
            name = f"{seed}-{i:04}"
            rng = random.Random(f"receipt/1/{name}")
            run = rng.randrange(1000, 1000000)
            count = rng.randrange(4, 29)
            planned = rng.sample(range(1, 10_000), count)
            if rng.getrandbits(1):
                planned = [f"attempt-{k}" for k in planned]
            job_codes = rng.sample(range(100, 10000), count)
            job_codes[1] = job_codes[0]
            target = rng.choice(("failed", "timeout", "cancelled", "skipped"))
            desired = rng.choice(("current", "removed", "absent"))
            query = {"select": "job", "where": {"state": target, "latest": True}}
            policy = {"index": "event", "expected": planned, "scope": {"run": run}, "query": query}
            answer = (
                {"status": "answer", "value": job_codes[0]}
                if desired == "current"
                else {"status": "missing"}
            )
            # Each of these full snapshots has exactly one answer or a known absence.
            rows = [
                dict(
                    run=run,
                    event=event,
                    job=job_codes[j],
                    latest=j != 0,
                    state=target
                    if (not j and desired != "absent" or j == 1 and desired == "current")
                    else "passed"
                    if j == 2
                    else "ok",
                )
                for j, event in enumerate(planned)
            ]
            for kind in FAULTS:
                spec = copy.deepcopy(policy)
                packet = dict(complete=True, rows=copy.deepcopy(rows), query=copy.deepcopy(query))
                records = packet["rows"]
                if kind == "reordered":
                    rng.shuffle(records)
                elif kind == "omitted":
                    records.pop(1)
                elif kind == "duplicate":
                    records[1] = records[2].copy()
                elif kind == "substitution":
                    records[1]["event"] = "extra" if type(planned[0]) is str else 0
                elif kind == "stale":
                    for row in records:
                        row["run"] -= 1
                elif kind == "partial":
                    packet["complete"] = False
                elif kind == "scope_removed":
                    del packet["query"]["where"]["latest"]
                elif kind == "changed_question":
                    packet["query"]["where"]["state"] = "passed"
                elif kind == "bool_as_int":
                    packet["query"]["where"]["latest"] = 1
                elif kind == "altered_state":
                    # Negative control. A correct ID is not proof of the payload value.
                    records[1]["state"] = "ok" if desired == "current" else target
                elif kind == "wrong_inventory":
                    # Negative control. A caller who supplies both lies consistently.
                    records.pop(1)
                    spec["expected"].pop(1)
                yield Delivery(name, kind, spec, packet, answer)
