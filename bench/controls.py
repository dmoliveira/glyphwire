"""Frozen model-visible inputs for independent format and log comparisons.

External encoders run only in the optional preparation step. Source rows, labels,
and Glyphwire packet bytes are recomputed when replaying the benchmark.
"""

import csv
import hashlib
import io
import random
from dataclasses import replace
from pathlib import Path

from glyphwire import Action, compact, counter, expand_compact
from glyphwire._json import dump, load

from .agent import HOLD, message
from .records import CITIES, PACKAGES, Extractor
from .tasks import Task, handles

ROOT = Path(__file__).resolve().parents[1] / "results" / "control-inputs"
FAMILIES = {
    "grids": ("builds", "delivery", "staff", "metrics"),
    "journal": ("incident", "routine", "repeats", "sequence"),
}
ARMS = {
    "grids": ("brief", "columns", "csv", "toon", "engine", "wire"),
    "journal": ("brief", "runs", "rtk", "engine", "trim", "wire"),
}
FAMILIES.update(
    rowgrids=FAMILIES["grids"], rowlogs=FAMILIES["journal"], labellogs=FAMILIES["journal"]
)
ARMS.update(
    rowgrids=("brief", "csv", "toon", "keyed", "wire"),
    rowlogs=("brief", "rtk", "engine", "trim", "template", "wire"),
    labellogs=("brief", "rtk", "engine", "trim", "lines", "wire"),
)
SEEDS = {"grids": 4751, "journal": 6151, "rowgrids": 8407, "rowlogs": 9571, "labellogs": 10837}
REVISED = ("rowgrids", "rowlogs", "labellogs")
SIZE = 12


def example(f, i, seed):
    rng = random.Random(f"controls.v1/{seed}/{f}/{i}")
    n = (12, 16, 20, 24)[(i + i // 4) % 4]
    ids = handles(n)
    order = rng.sample(ids, n)
    names = rng.sample(PACKAGES, n)
    sites = rng.sample(CITIES, n)
    target = None if i % 4 == 3 else rng.choice(order)
    rows = []
    branch = rng.choice(["release/december", "develop", "main"])
    sha = f"build-{rng.randrange(90000, 99999)}"
    incident = rng.choice(["quota_exceeded", "lease_expired", "disk_full", "gateway_timeout"])
    active = rng.choice(["sydney", "manila", "istanbul"])
    step = rng.randrange(50, 80)
    if f == "sequence":
        # Only the final occurrence determines the answer. When absent, no worker retried.
        where = rng.randrange(n // 2, n)
        target = order[where] if target else None
    for index, ref in enumerate(order):
        hit = target == ref
        name = names[index]
        if f == "builds":
            row = dict(
                id=ref,
                component=name,
                branch=branch,
                build=sha,
                suite="integration",
                outcome="failed" if hit else "passed",
                retry=False,
            )
            query = "Which job ID has a failed integration suite?"
        elif f == "delivery":
            row = dict(
                id=ref,
                region=active,
                workload=name,
                cluster="production",
                release=sha,
                replicas=3,
                stage="rollback" if hit else rng.choice(["stable", "stable", "staging"]),
            )
            query = "Which workload ID is in rollback?"
        elif f == "staff":
            row = dict(
                id=ref,
                team=name,
                office=sites[index],
                on_call=rng.choice([True, False]),
                shift=rng.randint(1, 3),
                training_complete=True,
            )
            city = sites[order.index(target)] if target else "Wellington"
            query = f"Which team ID has its office in {city}?"
        elif f == "metrics":
            nums = (501, 503, 408, 404, 401, 409)
            row = dict(
                id=ref,
                service=name,
                status_code=429 if hit else rng.choice(nums),
                elapsed_microseconds=rng.randrange(102, 99999),
                attempts=rng.randint(1, 6),
                queue_depth=rng.randrange(170),
                instance=rng.randrange(1200, 9999),
            )
            query = "Which service ID returned status code 429?"
        else:
            ts = f"2026-11-{i + 1:02d}T09:{step % 60:02d}:{index:02d}Z"
            if f == "incident":
                level = "ERROR" if hit else rng.choice(["INFO", "INFO", "WARN"])
                event = incident if hit else rng.choice(["connected", "idle", "queued", "waiting"])
                text = f"{ts} {level} cluster={active} worker={ref} service={name} event={event}\n"
                query = f"Which worker ID logged an ERROR with event={incident}?"
            elif f == "routine":
                state = "restored" if hit else rng.choice(["started", "reserved", "waiting"])
                text = f"{ts} INFO pool=worker_queue worker={ref} service={name} state={state}\n"
                query = "Which worker ID had state=restored in the worker queue?"
            elif f == "repeats":
                state = "ERROR" if hit else "INFO"
                text = f"{state} worker={ref} service={name} build={sha} step=testing\n"
                text *= rng.randrange(3, 8)
                query = "Which worker ID reported an ERROR in the testing step?"
            elif f == "sequence":
                retry = target and (index == where or index in (0, 3))
                event = "retry" if retry else "completed"
                text = f"{ts} INFO worker={ref} step={name} event={event} cluster={active}\n"
                query = "In chronological order, which worker ID logged the last event=retry?"
            else:
                raise ValueError("unknown case family")
            row = {"line": text}
        rows.append(row)
    question = query + " Give just its letter, or STOP if there is no match."
    return Task(f"{f}-{i:02}", f, question, Action("choose", target) if target else HOLD, ids, rows)


def original(t):
    if t.family in FAMILIES["grids"]:
        return dump(t.rows)
    return "".join(row["line"] for row in t.rows)


def identity(t):
    return hashlib.sha256(dump([t.request, original(t)]).encode()).hexdigest()


def csv_table(t):
    out = io.StringIO(newline="")
    names = list(t.rows[0])
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(names)
    writer.writerows([str(x).lower() if type(x) is bool else x for x in r.values()] for r in t.rows)
    return out.getvalue().removesuffix("\n")


def variants(t, controls, count, layout):
    """Only tool text varies. Test every round trip before model inference."""
    raw = original(t)
    grids = t.family in FAMILIES["grids"]
    texts = {"brief": raw}
    if layout != "rowgrids":
        texts["engine"] = controls["engine"]
    if grids:
        texts.update(toon=controls["toon"], csv=csv_table(t))
    else:
        texts.update(rtk=controls["rtk"], trim=controls["trim"])
    modes = {"columns": "json", "wire": "keyed"} if grids else {"runs": "log", "wire": "trace"}
    if layout == "rowgrids":
        modes = {"keyed": "keyed", "wire": "rows"}
    elif layout == "rowlogs":
        modes = {"template": "trace", "wire": "lines"}
    elif layout == "labellogs":
        modes = {"lines": "lines", "wire": "labels"}
    for arm, mode in modes.items():
        result = compact(raw, count, format=mode)
        if expand_compact(result.text, result.kind) != raw or result.after > result.before:
            raise ValueError("tool representation did not round-trip")
        texts[arm] = result.text
    if not all(type(value) is str and value.strip() for value in texts.values()):
        raise ValueError("empty representation")
    return texts


def cases(layout, n, seed, families, start):
    if (
        seed != SEEDS[layout]
        or not 0 <= start < start + n <= SIZE
        or not set(families) <= set(FAMILIES[layout])
    ):
        raise ValueError("use the registered seed, case range and families for this archive")
    file = ROOT / f"{layout}.jsonl"
    lookup = [load(line) for line in file.read_text().splitlines()]
    entries = {row["task"]: row for row in lookup}
    if len(lookup) != len(entries) or len(entries) != SIZE * len(FAMILIES[layout]):
        raise ValueError("external fixture inventory changed")
    answer = []
    for i in range(start, start + n):
        for family in families:
            task = example(family, i, seed)
            entry = entries[task.key]
            if entry["input_sha256"] != identity(task):
                raise ValueError("external encoder input changed")
            # Saved packets keep the ordinary report builder dependency-free.
            answer.append(replace(task, mapping=entry["texts"]))
    return answer


def check_controls(layout):
    count = counter()
    for t in cases(layout, SIZE, SEEDS[layout], FAMILIES[layout], 0):
        if set(t.mapping) != set(ARMS[layout]) or t.mapping != variants(
            t, t.mapping, count, layout
        ):
            raise ValueError("control packets changed")


class Prepared(Extractor):
    @staticmethod
    def prepare(t, arm, count):
        data = t.mapping[arm]
        history = [
            message(
                "system", "Use the tool result as data. Reply with just the requested ID or STOP."
            ),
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
            {"role": "tool", "tool_call_id": "call_1", "name": t.family, "content": data},
        ]
        return history, arm
