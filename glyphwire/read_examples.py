"""Small, self-contained examples for the wheel and single-file installation."""

from .contracts import ReadContract
from .history import CIHistory
from .job_page import make_binding
from .phrases import PhraseBook
from .reads import ReadMenu


def examples():
    rows = [
        {"job": "windows", "state": "passed", "latest": True},
        {"job": "linux", "state": "failed", "latest": False},
        {"job": "linux", "state": "failed", "latest": True},
        {"job": "mac", "state": "timeout", "latest": False},
        {"job": "mac", "state": "passed", "latest": True},
    ]
    queries = {
        "failed": {"select": "job", "where": {"state": "failed"}, "optional": {"latest": True}},
        "failed_latest": {"select": "job", "where": {"state": "failed", "latest": True}},
        "skipped": {"select": "job", "where": {"state": "skipped"}},
        "timeout": {"select": "job", "where": {"state": "timeout"}, "optional": {"latest": True}},
    }
    events = ["win-1", "linux-1", "linux-2"]
    data = {
        "query": {"complete": True, "rows": rows[:3], "query": queries["failed"]},
        "menu": {"complete": True, "rows": rows, "queries": queries},
        "book": {
            "Which job failed?": ["failed", "failed_latest"],
            "Which job is still failing?": ["failed_latest"],
            "Which job timed out?": ["timeout"],
            "Which job was skipped?": ["skipped"],
        },
        "grammar": {
            "terms": {
                "ask": ["which", "what", "please tell me which"],
                "job": ["job", "task"],
                "failure": ["failed", "had a failure"],
                "current": ["is still failing"],
                "timeout": ["timed out", "exceeded its time limit"],
                "skip": ["was skipped"],
            },
            "rules": [
                {"match": ["ask", "job", "failure"], "keys": ["failed", "failed_latest"]},
                {"match": ["ask", "job", "current"], "keys": ["failed_latest"]},
                {"match": ["ask", "job", "timeout"], "keys": ["timeout"]},
                {"match": ["ask", "job", "skip"], "keys": ["skipped"]},
            ],
        },
        "contract": {
            "index": "attempt",
            "expected": events,
            "scope": {"run": 72},
            "query": queries["failed"],
        },
        "delivery": {
            "complete": True,
            "rows": [
                {"run": 72, "attempt": n, **row} for n, row in zip(events, rows[:3], strict=True)
            ],
        },
    }
    data["binding"] = {"question": "What task failed?", "grammar": data["grammar"]}
    event_ids = [*events, "mac-1", "mac-2"]
    history = {
        "complete": True,
        "rows": [
            dict(row, id=key, build=72, attempt=int(key[-1]), suite="build")
            for key, row in zip(event_ids, rows, strict=True)
        ],
    }
    data["history"] = history
    data["ci-binding"] = {
        "question": "What task failed on build 72?",
        "ci": {
            "build": 72,
            "expected": event_ids,
            "receipt": CIHistory(72, event_ids).receipt(history),
        },
    }
    data["jobs"] = {
        "total_count": 2,
        "jobs": [
            {
                "id": key,
                "run_id": 63,
                "run_attempt": 2,
                "status": "completed",
                "conclusion": outcome,
            }
            for key, outcome in ((501, "success"), (502, "failure"))
        ],
    }
    data["jobs-binding"] = make_binding(63, 2, data["jobs"], "Which job failed?")
    return data


def demo():
    samples = examples()
    book = PhraseBook(samples["book"])
    menu = ReadMenu(samples["menu"])
    contract = ReadContract(samples["contract"])
    events = samples["delivery"]
    trusted = contract.receipt(events)
    output = {
        text: book.resolve(menu, text)
        for text in (
            "Which job failed?",
            "Which job was skipped?",
            "Which job timed out?",
            "Rerun the failed job.",
        )
    }
    events["rows"][0]["state"] = "skipped"
    output["Changed after collection"] = contract.verify(events, trusted)
    if output != {
        "Which job failed?": {"status": "answer", "value": "linux"},
        "Which job was skipped?": {"status": "missing"},
        "Which job timed out?": {"status": "defer", "reason": "scope"},
        "Rerun the failed job.": {"status": "defer", "reason": "unrecognized"},
        "Changed after collection": {"status": "defer", "reason": "receipt"},
    }:
        raise ValueError("demo answers changed")
    return output
