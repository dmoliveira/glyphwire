"""Read one trusted GitHub Actions run attempt from stdin. Makes no network requests."""

import argparse
import sys

from glyphwire import ReadContract, ReadGrammar
from glyphwire._json import MAX_BYTES, MAX_INT, check_json, dump, load

_WORDS = {
    "failure": ["failed", "had a failure"],
    "success": ["passed", "succeeded"],
    "skipped": ["were skipped", "was skipped"],
    "cancelled": ["were cancelled", "were canceled", "was cancelled", "was canceled"],
    "timed_out": ["timed out"],
}
_ALLOWED = (*_WORDS, "neutral", "stale", "action_required", "startup_failure")
_PREFIX = {"one": ["which job", "what job id"], "count": ["how many jobs", "count jobs that"]}
_TERMS = {**_PREFIX, **_WORDS}
_RULES = [
    {"match": [mode, state], "keys": [mode + "_" + state]} for mode in _PREFIX for state in _WORDS
]
GRAMMAR = ReadGrammar(dict(terms=_TERMS, rules=_RULES))
HOLD = {"status": "defer", "reason": "source"}


def valid_id(value):
    return type(value) is int and 0 < value <= MAX_INT


def source(run, attempt, response):
    """At the trusted source only. Require one complete page, capped at 100 jobs."""
    if not valid_id(run) or not valid_id(attempt) or type(response) is not dict:
        raise ValueError("invalid attempt")
    count, jobs = response.get("total_count"), response.get("jobs")
    if type(jobs) is not list or not valid_id(count) or count != len(jobs) or count > 100:
        raise ValueError("expected the complete list for one attempt")
    seen = set()
    rows = []
    for job in jobs:
        if type(job) is not dict or not valid_id(job.get("id")) or job["id"] in seen:
            raise ValueError("invalid job ID")
        if (
            job.get("status") != "completed"
            or job.get("conclusion") not in _ALLOWED
            or not valid_id(job.get("run_id"))
            or job["run_id"] != run
            or not valid_id(job.get("run_attempt"))
            or job["run_attempt"] != attempt
        ):
            raise ValueError("scope or conclusion unknown")
        seen.add(job["id"])
        rows.append({k: job[k] for k in ("id", "run_id", "run_attempt", "conclusion")})
    check_json(rows)
    return {"complete": True, "rows": rows}


def prepare(run, attempt, response, question):
    """The host supplies scope and raw wording. Never let an agent preselect the result."""
    keys = GRAMMAR.keys_for(question)
    if len(keys) != 1:
        return None
    mode, state = keys[0].split("_", 1)
    data = source(run, attempt, response)
    spec = {
        "index": "id",
        "expected": [r["id"] for r in data["rows"]],
        "scope": {"run_id": run, "run_attempt": attempt},
        "query": {"select": "id", "where": {"conclusion": state}, "mode": mode},
    }
    contract = ReadContract(spec)
    if contract.check(data)["status"] == "defer":
        return None
    return spec, contract.receipt(data), data


def answer(run, attempt, response, question):
    try:
        plan = prepare(run, attempt, response, question)
        if plan is None:
            return {"status": "defer", "reason": "question"}
        spec, token, delivery = plan
        return ReadContract(spec).verify(delivery, token)
    except ValueError:
        return HOLD.copy()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=int)
    p.add_argument("attempt", type=int)
    p.add_argument("question")
    args = p.parse_args()
    try:
        page = load(sys.stdin.buffer.read(MAX_BYTES + 1).decode())
    except ValueError:
        p.error("expected one bounded JSON reply")
    print(dump(answer(args.run, args.attempt, page, args.question)))
