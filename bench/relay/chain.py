"""Account separately for fresh recipient usage and the reconstructed two-stage cost."""

import json
import sys
from pathlib import Path

from glyphwire._json import load

from . import handoff, references
from .data import OUT
from .report import contrast, score, summarize
from .study import MODELS


def parse(text):
    try:
        items = load(text)
    except (ValueError, TypeError):
        return None
    if (
        type(items) is not list
        or len(items) != 3
        or type(items[0]) is not int
        or type(items[1]) is not int
        or not 0 <= items[1] <= items[0]
        or items[2] not in ("failure", "cancelled", "skipped", "none")
    ):
        return None
    return items


def count(plan, r, sender, passed, invalid, frame):
    used = [sender, r] if sender else [r]
    sessions = [z["steps"] for z in used]
    prompt = sum(x for steps in sessions for x, _ in steps)
    cached = sum(x for steps in sessions for _, x in steps)
    output = sum(z["output"] for z in used)
    calls = sum(z["calls"] for z in used)
    elapsed = sum(z["elapsed"] for z in used)
    return dict(
        **plan,
        task_id=plan["task"],
        rep=0,
        passed=passed,
        first_correct=passed,
        invalid=invalid,
        turns=sum(map(len, sessions)),
        calls=calls,
        tool_calls=calls,
        dep_reads=0,
        contexts=0,
        tool_violation=False,
        frames=len(used),
        wire_bytes=len(used) * len(frame.encode()),
        tool_ms=1000 * (r["prep"] + (sender["trace"][0]["seconds"] if sender else 0)),
        seconds=elapsed,
        elapsed_seconds=elapsed,
        prompt_tokens=prompt,
        cached_prompt_tokens=cached,
        completion_tokens=output,
        session_prompts=sessions,
        tokens=prompt + output,
        cached=cached,
        uncached=prompt - cached,
        output=output,
    )


def summary(records):
    arms = handoff.ARMS

    def table(rs):
        return summarize(rs, arms)

    return dict(
        totals=table(records),
        directions={m: table([r for r in records if r["model"] == m]) for m in MODELS},
        comparison=contrast(records, *arms),
    )


def analyze(raw):
    consumers = []
    combined = []
    errors = []
    answers = []
    for (p, page, sender), line in zip(handoff.schedule(), raw.splitlines(), strict=True):
        r = load(line)
        text = handoff.prepare(p, page, sender)
        if (
            not p.items() <= r.items()
            or handoff.signature(text) != r["hash"]
            or r["calls"] != 0
            or not r["steps"]
            or not 0 <= r["prep"] < r["elapsed"]
            or not 0 < r["seconds"] <= r["elapsed"]
            or r["prep"] + r["seconds"] > r["elapsed"] + 1e-6
        ):
            raise ValueError("consumer observation drift")
        source_plan = {k: v for k, v in p.items() if k != "recipient"}
        if not score(sender, source_plan, page, references)["passed"]:
            raise ValueError("producer drift")
        expected = handoff.expected(page, p["target"])
        answer = parse(r["reply"])
        passed = expected == answer
        if not passed:
            errors.append(dict(**p, expected=expected, reply=r["reply"]))
        frame = references.provide(page, p["arm"])[1][0]
        consumers.append(count(p, r, None, passed, answer is None, frame))
        combined.append(count(p, r, sender, passed, answer is None, frame))
        answers.append(
            dict(
                **p,
                expected=expected,
                answer=answer,
                producer_tokens=combined[-1]["tokens"] - consumers[-1]["tokens"],
                recipient_tokens=consumers[-1]["tokens"],
            )
        )
    return dict(
        recipient=summary(consumers), combined=summary(combined), errors=errors, cases=answers
    )


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "consumers.jsonl"
    print(json.dumps(analyze(path.read_text()), indent=2))
