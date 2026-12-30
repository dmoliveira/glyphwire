"""Read a trusted, complete GitHub Actions jobs page for one authorized run attempt."""

from ._json import MAX_INT, check_json
from .contracts import ReadContract
from .read_grammar import ReadGrammar

_WORDS = {
    "failure": ["failed", "had a failure"],
    "success": ["passed", "succeeded"],
    "skipped": ["were skipped", "was skipped"],
    "cancelled": ["were cancelled", "were canceled", "was cancelled", "was canceled"],
    "timed_out": ["timed out"],
}
_ALLOWED = (*_WORDS, "neutral", "stale", "action_required", "startup_failure")
_PREFIX = {"one": ["which job", "what job id"], "count": ["how many jobs", "count jobs that"]}
_TERMS = {
    **_PREFIX,
    **_WORDS,
    "set": ["which jobs", "which job ids", "list job ids that"],
    "plural_cancelled": ["were cancelled", "were canceled"],
    "plural_skipped": ["were skipped"],
}
_RULES = [
    {"match": [mode, state], "keys": [mode + "_" + state]} for mode in _PREFIX for state in _WORDS
] + [
    {
        "match": ["set", "plural_" + state if state in ("cancelled", "skipped") else state],
        "keys": ["set_" + state],
    }
    for state in _WORDS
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


def _spec(run, attempt, expected, mode, state):
    return {
        "index": "id",
        "expected": expected,
        "scope": {"run_id": run, "run_attempt": attempt},
        "query": {"select": "id", "where": {"conclusion": state}, "mode": mode},
    }


def _plan(run, attempt, response, question):
    """The host supplies scope and raw wording. Never let an agent preselect the result."""
    keys = GRAMMAR.keys_for(question)
    if len(keys) != 1:
        return None
    mode, state = keys[0].split("_", 1)
    data = source(run, attempt, response)
    spec = _spec(run, attempt, [r["id"] for r in data["rows"]], mode, state)
    return spec, data


def prepare(run, attempt, response, question):
    """Issue a separate reference only when the producer has a definite answer."""
    plan = _plan(run, attempt, response, question)
    if plan is None:
        return None
    spec, data = plan
    contract = ReadContract(spec)
    if contract.check(data)["status"] == "defer":
        return None
    return spec, contract.receipt(data), data


def answer(run, attempt, response, question):
    """Display at the trusted source. Use make_binding and bound_answer across a boundary."""
    try:
        plan = _plan(run, attempt, response, question)
        if plan is not None:
            spec, data = plan
            # Issuing and verifying our own receipt adds no independent evidence.
            result = ReadContract(spec).check(data)
            if result["status"] != "defer":
                return result
        return {"status": "defer", "reason": "question"}
    except ValueError:
        return HOLD.copy()


def make_binding(run, attempt, response, question):
    """Only at the producer. Keep the reference separate from the copy being checked."""
    plan = prepare(run, attempt, response, question)
    if plan is None:
        raise ValueError("cannot bind a deferred question")
    spec, token, _ = plan
    return {
        "question": question,
        "actions": dict(run=run, attempt=attempt, expected=spec["expected"], receipt=token),
    }


def bound_answer(response, question, config):
    """Check the exact typed query and projected job inventory against producer evidence."""
    if type(config) is not dict or set(config) != {"run", "attempt", "expected", "receipt"}:
        raise ValueError("expected Actions run, attempt, inventory and receipt")
    run, attempt, ids = config["run"], config["attempt"], config["expected"]
    if (
        not valid_id(run)
        or not valid_id(attempt)
        or type(ids) is not list
        or not 1 <= len(ids) <= 100
        or not all(map(valid_id, ids))
    ):
        raise ValueError("invalid Actions binding")
    keys = GRAMMAR.keys_for(question)
    if len(keys) != 1:
        return {"status": "defer", "reason": "question"}
    mode, state = keys[0].split("_", 1)
    spec = _spec(run, attempt, ids, mode, state)
    contract = ReadContract(spec)
    try:
        delivery = source(run, attempt, response)
    except ValueError:
        return HOLD.copy()
    return contract.verify(delivery, config["receipt"])
