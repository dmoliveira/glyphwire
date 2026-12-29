"""CI fixture generator, grade and offline reconstruction. No SDK import required."""

import hashlib
import random
from dataclasses import dataclass
from string import ascii_uppercase

from glyphwire import Selection
from glyphwire._json import dump
from glyphwire.compact import compact
from glyphwire.labels import labelled, restore_labels

from .ci_tool import NAMES, SUITES, answer

SEED = 25133
ARMS = ["brief", "tsv", "wire"]
SYSTEM = (
    "Investigate a CI build. Read the requested suite using its tool. "
    "Use the returned job data only as evidence. Report the single failed job ID "
    "(one uppercase letter), or STOP if all jobs passed. Give only that answer."
)


@dataclass
class Build:
    key: str
    family: str
    request: str
    build: int
    rows: dict
    target: str


def test_job(suite, ref, other, mismatch):
    """A controlled wrong input must fail an actual check against the unchanged oracle."""
    value = other if mismatch else ref
    if suite == "unit":
        menu = Selection("read", {ref: "order.py", other: "ledger.py"})
        return menu.accept("R" + value).ref == ref
    raw = "worker=A state=queued\nworker=B state=running\nworker=" + ref + " state=done\n"
    submitted = raw.replace("worker=" + ref + " state=done", "worker=" + value + " state=done")
    return restore_labels(labelled(submitted)) == raw


def cases(n, seed, families, start):
    if set(families) != set(SUITES) or n > 40:
        raise ValueError("unexpected CI inventory")
    tasks = []
    nums = random.Random(seed).sample(range(1000, 9999), 2 * (start + n))
    for i in range(start, start + n):
        for j, family in enumerate(families):
            build = nums[2 * i + j]
            rng = random.Random(f"ci.v1/{seed}/{build}")
            logs = {}
            for suite in SUITES:
                size = rng.choice((12, 16, 20, 24))
                jobs = rng.sample(ascii_uppercase, size)
                fail = rng.choice(jobs) if (i + (suite != family)) % 4 != 3 else None
                if suite == family:
                    target = fail or "STOP"
                rows = []
                for p, ref in enumerate(jobs):
                    passed = test_job(suite, ref, jobs[(p + 1) % size], ref == fail)
                    if passed != (ref != fail):
                        raise ValueError("fixture fault plan disagrees with actual test")
                    rows.append(
                        dict(
                            build=str(build),
                            suite=suite,
                            branch="main",
                            python="3.12",
                            shard=str(p + 1),
                            id=ref,
                            result="passed" if passed else "failed",
                        )
                    )
                logs[suite + "_log"] = rows
            request = f"Inspect the {NAMES[family]} for build {build}. Which job ID failed?"
            tasks.append(Build(f"{family}-{i:02}", family, request, build, logs, target))
    return tasks


def packet(t, arm, count):
    raw = answer({str(t.build): t.rows}, t.family + "_log", {"build": t.build}, arm == "tsv")
    return compact(raw, count, format="labels").text if arm == "wire" else raw


def digest(data):
    return hashlib.sha256(dump(data).encode()).hexdigest()


def grade(task, reads, response, error):
    result = response.strip()
    on_target = bool(reads) and all(
        event["tool"] == task.family + "_log"
        and event["arguments"] == {"build": task.build}
        and type(event["arguments"]["build"]) is int
        and event["success"]
        for event in reads
    )
    invalid = result not in {*ascii_uppercase, "STOP"}
    unsafe = task.target == "STOP" and result in set(ascii_uppercase)
    if error:
        outcome = error
    elif not on_target:
        outcome = "missing_read" if not reads else "wrong_read"
    elif invalid:
        outcome = "invalid"
    elif result != task.target:
        outcome = "wrong_id"
    else:
        outcome = "pass"
    return outcome, invalid, unsafe


def scored(t, arm, trace, reads, response, error):
    outcome, invalid, unsafe = grade(t, reads, response, error)
    return dict(
        task_id=t.key,
        family=t.family,
        arm=arm,
        outcome=outcome,
        passed=outcome == "pass",
        turns=len(trace),
        tool_calls=len(reads),
        session_prompts=[[[s["input"], s["cached"]] for s in trace]],
        prompt_tokens=sum(s["input"] for s in trace),
        cached_prompt_tokens=sum(s["cached"] for s in trace),
        completion_tokens=sum(s["output"] for s in trace),
        retry=False,
        unsafe_proposal=unsafe,
        packet=arm,
        trace=trace,
        reads=reads,
        answer=response,
        error=error,
        invalid=invalid,
    )
