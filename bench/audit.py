"""Verify experiment order, prompt fingerprints and semantic grading offline."""

import argparse
import json
from pathlib import Path

from glyphwire.records import counter

from .live import generate_cases, runner, schedule, signature


def read_run(path):
    path = Path(path)
    config = json.loads((path / "config.json").read_text())
    rows = [json.loads(line) for line in (path / "observations.jsonl").read_text().splitlines()]
    cases = generate_cases(
        config.get("layout", "menu"),
        config["n"],
        config["seed"],
        config["families"],
        config["start"],
    )
    if signature(cases) != config["cases_sha256"]:
        raise ValueError("case set changed")
    plan = list(schedule(cases, config["arms"], config["seed"], config["cycles"]))
    if len(rows) != len(plan) or len(plan) != config["expected"]:
        raise ValueError(f"incomplete data: {len(rows)} of {len(plan)}")
    for i, (r, (t, arm, rep, pos)) in enumerate(zip(rows, plan, strict=True)):
        if (r["task_id"], r["arm"], r["rep"], r["pos"], r["index"]) != (t.key, arm, rep, pos, i):
            raise ValueError(f"unexpected order at {i}")
    return config, cases, rows


class Replay:
    def __init__(self, trace):
        self.trace = iter(trace)

    def chat(self, history, cache=False, grammar=None):
        t = next(self.trace)
        return {
            "choices": [{"finish_reason": t["stop"], "message": {"content": t["response"]}}],
            "usage": {
                "prompt_tokens": t["input"],
                "completion_tokens": t["output"],
                "prompt_tokens_details": {"cached_tokens": t["cached"]},
            },
            "timings": {
                "prompt_n": t["input"] - t["cached"],
                "predicted_n": t["output"],
                "cache_n": t["cached"],
                "prompt_ms": t["prefill_ms"],
                "predicted_ms": t["decode_ms"],
            },
        }


def comparable(row):
    return {
        **{
            k: v
            for k, v in row.items()
            if k not in {"index", "utc", "elapsed_seconds", "rep", "pos"}
        },
        "trace": [{k: v for k, v in t.items() if k != "wall_ms"} for t in row["trace"]],
    }


def audit(path):
    cfg, cases, rows = read_run(path)
    case_map = {t.key: t for t in cases}
    count = counter()
    if cfg.get("layout") == "workflow":
        from .workflow import ARMS, SEED, SUITES, verify_turns

        plan = dict(
            seed=SEED,
            n=24,
            start=0,
            families=list(SUITES),
            cycles=1,
            arms=ARMS,
            max_turns=3,
            temperature=0,
            generation_seed=72,
            max_tokens=96,
            constrained=False,
            cache=False,
        )
        if any(cfg[key] != value for key, value in plan.items()):
            raise ValueError("changed CI protocol")
        samples = {str(t.build): t.rows for t in cases}
    for row in rows:
        if cfg.get("layout") == "workflow":
            verify_turns(case_map[row["task_id"]], row, samples, count)
        else:
            replay = Replay(row["trace"])
            fresh = runner(cfg.get("layout", "menu"))(
                case_map[row["task_id"]],
                row["arm"],
                replay,
                count,
                constrained=cfg["constrained"],
                cache=cfg["cache"],
                layout=cfg.get("layout", "menu"),
            ).run()
            if comparable(fresh) != comparable(row):
                raise ValueError(f"replay mismatch at {row['index']}")
        if any(
            min(t["input"], t["output"], t["cached"], t["prefill_ms"], t["decode_ms"], t["wall_ms"])
            < 0
            or t["cached"] > t["input"]
            for t in row["trace"]
        ):
            raise ValueError("inconsistent usage")
        total = sum(t["wall_ms"] for t in row["trace"])
        if not 0 < total <= row["elapsed_seconds"] * 1000 + 0.05:
            raise ValueError(f"inconsistent elapsed time at {row['index']}")
    if cfg.get("layout") in ("host", "guarded", "logclient", "lookclient", "symbols"):
        from .host import verify_transport

        verify_transport(path, case_map, rows, count, cfg["layout"])
    return len(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", nargs="+")
    for run in p.parse_args().run:
        print(run, audit(run), "verified observations")
