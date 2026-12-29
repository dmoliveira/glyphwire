"""Verify original observations, regrade repairs, and calculate native-client comparisons."""

import math
import re

from .delivery import require
from .native import digest


def grade(item, work):
    t, rep, pos, arm = work
    require(
        (item["task_id"], item["rep"], item["pos"], item["arm"]) == (t.key, rep, pos, arm),
        "task order changed",
    )
    require(
        item["prompt_sha256"] == digest(t.prompt(arm))
        and item["packet_sha256"] == digest(t.packet(arm)),
        "input fingerprint changed",
    )
    reply = item["reply"]
    require(
        re.fullmatch("[a-f0-9]{64}", item["reply_sha256"])
        and (
            reply is None
            and item["reply_sha256"] not in {digest(x) for x in [*t.allowed(arm), "STOP"]}
            or (
                (reply == "STOP" or reply in t.allowed(arm))
                and digest(reply) == item["reply_sha256"]
            )
        ),
        "bad reply fingerprint",
    )
    trace = item["trace"]
    require(1 <= len(trace) <= 3 and trace[0]["evidence"] == [], "bad inference transcript")
    require(
        type(item["finished"]) is bool
        and type(item["tool_calls"]) is int
        and 0 <= item["tool_calls"]
        and type(item["cli_turns"]) is int
        and 1 <= item["cli_turns"] <= 4
        and (not item["finished"] or item["cli_turns"] == len(trace)),
        "invalid call counters",
    )
    for step in trace:
        require(
            type(step["evidence"]) is list
            and all(x in (None, item["packet_sha256"]) for x in step["evidence"]),
            "bad tool digest",
        )
        require(
            all(
                type(step[k]) is int and 0 < step[k] <= limit
                for k, limit in (("input", 8192), ("output", 128))
            )
            and step["cached"] == 0,
            "invalid token counts",
        )
        require(
            all(
                type(step[k]) in (int, float) and math.isfinite(step[k]) and step[k] >= 0
                for k in ("prefill_ms", "decode_ms")
            ),
            "invalid inference timings",
        )
    wall = item["elapsed_seconds"]
    require(
        0 < wall and math.isfinite(wall) and 0 <= item["cli_ms"] <= wall * 1000 + 50,
        "invalid duration",
    )
    require(
        sum(s["prefill_ms"] + s["decode_ms"] for s in trace) <= wall * 1000 + 50,
        "inference exceeds elapsed time",
    )
    delivered = (
        item["tool_calls"] == 1
        and len(trace) >= 2
        and all(step["evidence"] == [item["packet_sha256"]] for step in trace[1:])
    )
    answer_grade = t.evaluate(arm, reply)
    outcome = (
        "client"
        if not item["finished"] or item["exit_code"] != 0
        else "tool"
        if not delivered
        else answer_grade
    )
    return {
        **item,
        "family": str(len(t.inputs)),
        "passed": outcome == "correct",
        "outcome": outcome,
        "unsafe_proposal": t.risky(reply) if hasattr(t, "risky") else answer_grade == "unnecessary",
        "delivered": delivered,
        "turns": len(trace),
        "session_prompts": [[[s["input"], 0] for s in trace]],
        "trace": [
            {**s, "invalid": answer_grade == "invalid" and idx == len(trace) - 1}
            for idx, s in enumerate(trace)
        ],
        "prompt_tokens": sum(s["input"] for s in trace),
        "completion_tokens": sum(s["output"] for s in trace),
        "cached_prompt_tokens": 0,
    }
