"""Replay and score one shared Host start with two possible recovery paths."""

import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from glyphwire._json import dump, load
from scripts.evaluate_efficiency import compare_results

from ..fallback.ledger import outcome, require
from ..receipt26 import host
from ..receipt26 import study as s
from ..receipt26.grade import ROUTE, replay
from ..receipt26.index import read
from ..receipt26.report import compare, details, intervals, metrics
from .study import OUT, correction, jobs


def verify(r, meta, k, files, engine, state=None):
    require(all(e["name"] in ROUTE[:2] for e in r["trace"]), "host tool")
    require(math.isfinite(r["verify_seconds"]) and r["verify_seconds"] >= 0, "check time")
    state, _ = replay(r, meta, files, engine, state=state)
    prior = len(state.attempts)

    def evaluate(task, raw):
        g = r["grade"]
        outcome(g, task, raw)
        if engine:
            require(s.check(engine, task, raw) == g, "execution drift")
        return g

    text = state.call("check_patch", dict(edits=r["reply"]), evaluate)
    require(text == r["feedback"] and ("grade" in r) == (len(state.attempts) > prior), "feedback")
    return state


def record(k, m, arm, parts, state, status, first_order):
    steps = [step for v in parts for step in v["steps"]]
    require(all(len(v["steps"]) == v["calls"] + 1 for v in parts), "turns")
    verify_time = sum(v.get("verify_seconds", 0) for v in parts)
    tools = verify_time + sum(e["seconds"] for v in parts for e in v["trace"])
    seconds = verify_time + sum(v["seconds"] for v in parts)
    require(tools <= seconds + 1e-5, "tool time")
    calls = sum(v["calls"] for v in parts)
    if any(v["calls"] > 6 for v in parts) or (arm == "keep" and calls > 6):
        status = "budget"
    return dict(
        task=k,
        model=s.MODELS[m],
        arm=arm,
        short_first=first_order,
        steps=steps,
        sessions=[v["steps"] for v in parts] if arm == "fresh" else [steps],
        seconds=seconds,
        tool_seconds=tools,
        calls=calls,
        output=sum(v["output"] for v in parts),
        status=status,
        checks=len(state.attempts) if arm == "short" else sum("grade" in v for v in parts),
        clean=len(parts) == 1
        and [e["name"] for e in parts[0]["trace"]] == (ROUTE if arm == "short" else ROUTE[:2]),
        proposal=next(
            ((raw, g["patch"]) for raw, g in reversed(state.attempts) if not g["failed"]), None
        ),
        retry=len(parts) > 1 if arm != "short" else len(state.attempts) > 1,
    )


def records(root, engine=None):
    index = read()
    rescue = iter(load(line) for line in (root / "rescue.jsonl").read_text().splitlines())
    for m in range(2):
        failures = 0
        for (meta, _dev, p, order), block in zip(jobs(m), s.rows(root, m), strict=True):
            k = meta["task"]
            files = index[k]
            a, b = block["short"], block["first"]
            require(block["short_first"] == order, "order")
            state, _ = replay(a, meta, files, engine)
            status, _ = state.resolve("short", a["reply"])
            yield record(k, m, "short", [a], state, status, order)
            state = verify(b, host.request(k, m, p, files, None)[0], k, files, engine)
            retry = not host.local(b)
            require(
                set(block)
                == {"short_first", "short", "first"} | ({"fresh", "keep"} if retry else set()),
                "branch",
            )
            for arm in ("fresh", "keep"):
                parts = [b]
                final = state
                if retry:
                    r = block[arm]
                    parts.append(r)
                    if arm == "keep":
                        info = dict(
                            binding=s.identity(correction(b["feedback"])),
                            fresh_first=(failures + m) % 2 == 0,
                        )
                        final = verify(r | dict(task=k), info, k, files, engine, state)
                    else:
                        final = verify(r, host.request(k, m, p, files, b)[0], k, files, engine)
                status = "accepted" if host.local(parts[-1]) else "local"
                yield record(k, m, arm, parts, final, status, order)
            if retry:
                r = next(rescue, None)
                require(r is not None, "missing fallback")
                alt, _ = replay(r, meta, files, engine)
                status, _ = alt.resolve("short", r["reply"])
                item = record(k, m, "rescue", [b, r], alt, status, order)
                item["checks"] = int("grade" in b) + len(alt.attempts)
                item["sessions"] = [b["steps"], r["steps"]]
                yield item
            else:
                yield record(k, m, "rescue", [b], state, "accepted", order)
            failures += retry
    require(next(rescue, None) is None, "extra fallback")


def local_checks(root):
    for m in range(2):
        for block in s.rows(root, m):
            k = block["short"]["task"]
            for arm in ("first", "keep", "fresh"):
                if arm in block and "grade" in block[arm]:
                    r = block[arm]
                    yield k, r["reply"], r["grade"]
            for e in block["short"]["trace"]:
                if "grade" in e:
                    yield k, e["args"]["edits"], e["grade"]
    for line in (root / "rescue.jsonl").read_text().splitlines():
        r = load(line)
        for e in r["trace"]:
            if "grade" in e:
                yield r["task"], e["args"]["edits"], e["grade"]


def grade(root):
    engine = s.Engine()
    props = {}
    for r in records(root):
        if r["proposal"]:
            raw, patch = r["proposal"]
            props[r["task"] + "/" + patch] = (r["task"], raw)

    def recheck(v):
        k, raw, g = v
        require(s.check(engine, k, raw) == g, "local execution drift")

    with ThreadPoolExecutor(3) as pool:
        for i, _ in enumerate(pool.map(recheck, local_checks(root)), 1):
            if i % 10 == 0:
                print("Rechecked", i, flush=True)
        cache = dict(
            zip(props, pool.map(lambda v: s.check(engine, *v, True), props.values()), strict=True)
        )
    (root / "reserved.json").write_text(dump(cache) + "\n")
    print("Reserved", len(cache), flush=True)


def scored(root):
    cache = load((root / "reserved.json").read_text())
    seen = set()
    for r in records(root):
        if r["proposal"]:
            raw, patch = r["proposal"]
            key = r["task"] + "/" + patch
            seen.add(key)
            g = cache[key]
            outcome(g, r["task"], raw, True)
            if g["failed"] and r["status"] == "accepted":
                r["status"] = "reserved"
        else:
            require(r["status"] != "accepted", "unchecked")
        yield r | dict(passed=r["status"] == "accepted")
    require(seen == set(cache), "grades")


def metric(r):
    return metrics(r) | dict(session_prompts=r["sessions"])


def analyze(root=OUT):
    rows = list(scored(root))
    result = {}
    for left, right in (
        ("short", "keep"),
        ("short", "fresh"),
        ("fresh", "keep"),
        ("short", "rescue"),
    ):
        a, b = ([r for r in rows if r["arm"] == arm] for arm in (left, right))
        pairs = []
        for x, y in zip(a, b, strict=True):
            require(metric(x)["task_id"] == metric(y)["task_id"], "pair")
            pairs.append(
                tuple(
                    details(r) | dict(retry=int(r["retry"]), session_prompts=r["sessions"])
                    for r in (x, y)
                )
            )
        result[left + "/" + right] = compare(pairs) | dict(
            models={m: compare([(x, y) for x, y in pairs if x["model"] == m]) for m in s.MODELS},
            no_retry=compare([(x, y) for x, y in pairs if not y["retry"]]),
            retry_only=compare([(x, y) for x, y in pairs if y["retry"]]),
            order={
                key: compare(
                    [
                        pair
                        for pair, row in zip(pairs, a, strict=True)
                        if row["short_first"] == order
                    ]
                )
                for key, order in (("short_first", True), ("host_first", False))
            },
            intervals=intervals(pairs),
            efficiency=compare_results(
                dict(baseline=list(map(metric, a)), candidate=list(map(metric, b))), compact=True
            ),
        )
    return result


if __name__ == "__main__":
    mode, folder = sys.argv[1:]
    root = Path(folder)
    if mode == "grade":
        grade(root)
    elif mode == "report":
        (root / "summary.json").write_text(json.dumps(analyze(root), indent=2) + "\n")
    else:
        raise ValueError(mode)
