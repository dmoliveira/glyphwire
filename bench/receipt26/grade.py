"""Validate a session from its events. Only explicit grading executes guest code."""

import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from glyphwire._json import dump, load

from ..fallback.ledger import outcome, require
from ..fallback.protocol import view
from .index import OUT, read
from .study import MODELS, TOOLS, Engine, Session, check, identity, rows, schedule

ROUTE = [t["name"] for t in TOOLS]
SCHEMAS = {t["name"]: set(t["inputSchema"]["required"]) for t in TOOLS}


def replay(r, meta, files, engine=None, *, state=None):
    require(meta.items() <= r.items(), "schedule drift")
    require(
        r["calls"] == len(r["trace"])
        and r["steps"]
        and r["output"] > 0
        and math.isfinite(r["seconds"])
        and r["seconds"] > 0,
        "incomplete session",
    )
    require(
        all(type(a) is type(b) is int and a > 0 and 0 <= b <= a for a, b in r["steps"]), "usage"
    )
    require(list(files.values()) == [view(r["task"], "full")], "source drift")
    state = state or Session(r["task"], files)
    responses = []
    for e in r["trace"]:
        name, args = e["name"], e["args"]
        require(
            name in SCHEMAS
            and set(args) == SCHEMAS[name]
            and all(isinstance(v, str) for v in args.values()),
            "tool",
        )
        require(math.isfinite(e["seconds"]) and e["seconds"] >= 0, "latency")

        def evaluate(k, raw, event=e):
            g = event["grade"]
            outcome(g, k, raw)
            if engine is not None:
                require(check(engine, k, raw) == g, "local execution drift")
            return g

        prior = len(state.attempts)
        text = state.call(name, args, evaluate)
        require(
            ("grade" in e) == (len(state.attempts) > prior) and identity(text) == e["response"],
            "tool response",
        )
        responses.append(text)
    return state, responses


def sessions(root, engine=None):
    index = read()
    for m in range(len(MODELS)):
        for (meta, _, _), r in zip(schedule(m), rows(root, m), strict=True):
            state, responses = replay(r, meta, index[meta["task"]], engine)
            yield r, state, responses


def grade(root, engine=None):
    recheck = engine is None
    if recheck:
        engine = Engine()
    proposals = {}
    for r, state, _ in sessions(root, engine if recheck else None):
        for raw, g in state.attempts:
            if not g["failed"]:
                proposals.setdefault(r["task"] + "/" + g["patch"], (r["task"], raw))

    def reserved(job):
        k, raw = job
        return check(engine, k, raw, True)

    with ThreadPoolExecutor(max_workers=3) as pool:
        cache = {}
        for key, result in zip(proposals, pool.map(reserved, proposals.values()), strict=True):
            cache[key] = result
            if len(cache) % 5 == 0:
                print("Reserved", len(cache), "of", len(proposals), flush=True)
    (root / "reserved.json").write_text(dump(cache) + "\n")
    print("Reserved proposals", len(cache), flush=True)


def scored(root=OUT):
    cache = load((root / "reserved.json").read_text())
    seen = set()
    for r, state, responses in sessions(root):
        status, _ = state.resolve(r["arm"], r["reply"])
        hidden = None
        for raw, g in state.attempts:
            if not g["failed"]:
                seen.add(r["task"] + "/" + g["patch"])
                hidden = cache[r["task"] + "/" + g["patch"]]
                outcome(hidden, r["task"], raw, True)
        if r["calls"] > 6:
            status = "budget"
        if status == "accepted" and hidden["failed"]:
            status = "reserved"
        tools = sum(e["seconds"] for e in r["trace"])
        require(tools <= r["seconds"] + 1e-5, "session time")
        yield r | dict(
            passed=status == "accepted",
            status=status,
            hidden=hidden,
            responses=responses,
            tool_seconds=tools,
            checks=len(state.attempts),
            clean=[e["name"] for e in r["trace"]] == ROUTE and len(state.attempts) == 1,
        )
    require(seen == set(cache), "unmatched grades")


if __name__ == "__main__":
    grade(Path(sys.argv[1]))
