"""Replay each host attempt, charging all retries to the matched task."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from glyphwire._json import dump, load
from scripts.evaluate_efficiency import compare_results

from ..fallback.ledger import outcome, require
from ..shape24.report import metrics
from .grade import ROUTE, replay, scored
from .host import jobs, local, request
from .index import OUT, read
from .report import compare, details, intervals
from .study import MODELS, Engine, check, rows


def attempts(root, engine=None):
    index = read()
    for m, model in enumerate(MODELS):
        for (k, p), block in zip(jobs(m), rows(root, m), strict=True):
            require(len(block) == (1 if local(block[0]) else 2), "retry")
            trace = []
            responses = []
            prompts = []
            for i, r in enumerate(block):
                meta, prompt = request(k, m, p, index[k], block[0] if i else None)
                prompts.append(prompt)
                require(all(e["name"] in ROUTE[:2] for e in r["trace"]), "host tools")
                state, text = replay(r, meta, index[k])
                require(
                    len(r["steps"]) == 1 + r["calls"] and r["verify_seconds"] >= 0, "host turns"
                )

                def evaluate(task, raw, record=r):
                    g = record["grade"]
                    outcome(g, task, raw)
                    if engine is not None:
                        require(check(engine, task, raw) == g, "host execution drift")
                    return g

                feedback = state.call("check_patch", dict(edits=r["reply"]), evaluate)
                require(
                    feedback == r["feedback"] and bool(state.attempts) == ("grade" in r), "feedback"
                )
                trace.extend(r["trace"])
                trace.append(
                    dict(
                        name="Host verification",
                        args=dict(edits=r["reply"]),
                        seconds=r["verify_seconds"],
                    )
                )
                responses.extend([*text, feedback])
            yield dict(
                task=k,
                model=model,
                arm="host",
                trace=trace,
                responses=responses,
                prompt="\n\nRetry session\n".join(prompts),
                reply=block[-1]["reply"],
                clean=[e["name"] for e in trace[:-1]] == ROUTE[:2],
                checks=sum("grade" in v for v in block),
                sessions=[v["steps"] for v in block],
                steps=[s for v in block for s in v["steps"]],
                calls=sum(v["calls"] for v in block),
                seconds=sum(v["seconds"] + v["verify_seconds"] for v in block),
                tool_seconds=sum(e["seconds"] for e in trace),
                output=sum(v["output"] for v in block),
                local=local(block[-1]),
            )


def key(r):
    return r["task"] + "/" + r["model"]


def grade(root, engine=None):
    recheck = engine is None
    engine = engine or Engine()
    data = [r for r in attempts(root, engine if recheck else None) if r["local"]]
    with ThreadPoolExecutor(3) as pool:
        results = pool.map(lambda r: check(engine, r["task"], r["reply"], True), data)
        cache = dict(zip(map(key, data), results, strict=True))
    (root / "reserved.json").write_text(dump(cache) + "\n")


def host_rows(root=OUT / "host"):
    cache = load((root / "reserved.json").read_text())
    for r in attempts(root):
        hidden = None
        status = "local"
        if r["local"]:
            hidden = cache.pop(key(r))
            outcome(hidden, r["task"], r["reply"], True)
            status = "reserved" if hidden["failed"] else "accepted"
        yield r | dict(hidden=hidden, status=status, passed=status == "accepted")
    require(not cache, "host grades")


def analyze(root=OUT / "host"):
    data = list(host_rows(root))
    by = {
        key(r): details(r) | dict(session_prompts=r["sessions"], retry=len(r["sessions"]) - 1)
        for r in data
    }
    main = list(scored(root.parent))
    result = {}
    for arm in ("short", "standard"):
        base = [r for r in main if r["arm"] == arm]
        pairs = [(details(r), by[key(r)]) for r in base]
        require(len(pairs) == len(by) == len(data), "pairs")
        result[arm] = compare(pairs) | dict(
            models={m: compare([(a, b) for a, b in pairs if a["model"] == m]) for m in MODELS},
            clean=compare([(a, b) for a, b in pairs if a["clean"] and b["clean"]]),
            intervals=intervals(pairs),
            efficiency=compare_results(
                dict(
                    baseline=list(map(metrics, base)),
                    candidate=[metrics(r) | dict(session_prompts=r["sessions"]) for r in data],
                ),
                compact=True,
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
