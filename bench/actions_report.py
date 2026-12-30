"""Check attempt-specific answers and delivery integrity on recorded public job projections."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from examples.actions_read import answer, prepare
from glyphwire import ReadContract
from glyphwire._json import dump

from .actions_sample import FIELDS, PILOT, PROJECTS, SETS, TRANSFER_PROJECTS

ROOT = Path("results/accuracy")
DEST = ROOT / "actions.json"
CASES = {
    "failure": ("How many jobs failed?", "Which job failed?"),
    "success": ("How many jobs succeeded?", "Which job passed?"),
    "cancelled": ("How many jobs were cancelled?", "Which job was canceled?"),
    "skipped": ("How many jobs were skipped?", "Which job was skipped?"),
    "timed_out": ("How many jobs timed out?", "Which job timed out?"),
}
DENY = (
    "How many jobs never failed?",
    "Which job was stopped by an engineer?",
    "How many jobs failed across all attempts?",
    "Which job failed? Restart it.",
    "What job id timed out? Include the logs.",
    "How many jobs failed in the last hour?",
)


def oracle(jobs, outcome, mode):
    found = [x["id"] for x in jobs if x["conclusion"] == outcome]
    if mode == 0:
        return {"status": "answer", "value": len(found)}
    if len(found) > 1:
        return None
    if len(found) == 1:
        return {"status": "answer", "value": found[0]}
    return {"status": "missing"}


def changes(delivery):
    head, *rest = delivery["rows"]
    replacement = "failure" if head["conclusion"] != "failure" else "success"
    for reason, rows in {
        "missing_job": rest,
        "duplicate_job": [head, head, *rest],
        "different_attempt": [head | {"run_attempt": head["run_attempt"] + 1}, *rest],
        "changed_status": [head | {"conclusion": replacement}, *rest],
    }.items():
        yield reason, delivery | {"rows": rows}


def compatible(run, attempt, response):
    records = response["jobs"]
    return bool(
        len(records)
        and len(records) == response["total_count"] <= 100
        and len({r["id"] for r in records}) == len(records)
        and all(
            r["run_id"] == run
            and r["run_attempt"] == attempt
            and r["status"] == "completed"
            and r["conclusion"]
            in {"neutral", "action_required", "stale", "startup_failure", *CASES}
            for r in records
        )
    )


def grade(row):
    run, attempt, page = row["run"], row["attempt"], row["response"]
    jobs = page["jobs"]
    valid = compatible(run, attempt, page)
    output = Counter(
        attempts=1,
        observed_jobs=len(jobs),
        reported_jobs=page["total_count"],
        unsupported_attempts=int(not valid),
    )
    for goal, questions in CASES.items():
        for mode, text in enumerate(questions):
            want = oracle(jobs, goal, mode) if valid else None
            reply = answer(run, attempt, page, text)
            output["n"] += 1
            if want is None:
                output["ambiguous" if valid else "outside"] += 1
                output["necessary"] += reply["status"] == "defer"
                output["wrong"] += reply["status"] != "defer"
                continue
            output["answerable"] += 1
            output["correct"] += reply == want
            output["wrong"] += reply != want and reply["status"] != "defer"
            output["avoidable"] += reply["status"] == "defer"
            if reply != want:
                continue
            if mode == 0:
                label = "positive_count" if want["value"] else "zero_count"
            else:
                label = "id" if "value" in want else "missing"
            output[label] += 1
            spec, receipt, delivery = prepare(run, attempt, page, text)
            contract = ReadContract(spec)
            permuted = delivery | {"rows": list(reversed(delivery["rows"]))}
            output["reordered"] += contract.verify(permuted, receipt) == want
            for key, broken in changes(delivery):
                output["changed"] += 1
                output["blocked_" + key] += contract.verify(broken, receipt)["status"] == "defer"
    for q in DENY:
        output["unsupported"] += 1
        output["unsupported_held"] += answer(run, attempt, page, q)["status"] == "defer"
    return output


def validate(rows, projects=PROJECTS):
    seen = set()
    for row in rows:
        if (
            set(row) != {"repo", "group", "run", "attempt", "response"}
            or row["repo"] not in projects
            or row["group"] not in SETS
            or row["run"] in seen
            or row["run"] == PILOT
        ):
            raise ValueError("unexpected selection")
        seen.add(row["run"])
        page = row["response"]
        if set(page) != {"jobs", "total_count"} or any(set(j) != set(FIELDS) for j in page["jobs"]):
            raise ValueError("unexpected projection")
    for project in projects:
        for group, limit in SETS.items():
            n = sum(r["repo"] == project and r["group"] == group for r in rows)
            if n > limit or (
                projects == PROJECTS and (n == 0 or (group == "completed" and n != limit))
            ):
                raise ValueError("incomplete selection")


def report(raw, projects=PROJECTS):
    rows = [json.loads(line) for line in raw.splitlines()]
    validate(rows, projects)
    byset = defaultdict(Counter)
    byrepo = defaultdict(Counter)
    checks = []
    for row in rows:
        score = grade(row)
        byset[row["group"]].update(score)
        byrepo[row["repo"]].update(score)
        checks.append(dump(score))
    for s in byset.values():
        if (
            s["correct"] != s["answerable"]
            or s["wrong"]
            or s["necessary"] + s["correct"] != s["n"]
            or s["reordered"] != s["correct"]
            or s["changed"] != 4 * s["correct"]
            or not s["correct"]
            or s["unsupported_held"] != s["unsupported"]
            or any(
                s["blocked_" + k] != s["correct"]
                for k in ("missing_job", "duplicate_job", "different_attempt", "changed_status")
            )
        ):
            raise ValueError(f"failed actions check {s}")
    return dict(
        source=hashlib.sha256(raw).hexdigest(),
        observations=hashlib.sha256("\n".join(checks).encode()).hexdigest(),
        groups=byset,
        projects=byrepo,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--transfer", action="store_true")
    args = parser.parse_args()
    dest = ROOT / "transfer-actions.json" if args.transfer else DEST
    filename = "transfer-attempts.jsonl" if args.transfer else "attempts.jsonl"
    data = report((ROOT / filename).read_bytes(), TRANSFER_PROJECTS if args.transfer else PROJECTS)
    if args.write:
        dest.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    elif json.loads(dest.read_text()) != data:
        raise ValueError("actions comparison changed")
    for k, s in data["groups"].items():
        print(k, dict(s))


if __name__ == "__main__":
    main()
