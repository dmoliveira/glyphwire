"""Regression check for explicit plural questions on the existing workflow records."""

import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire.job_page import answer, make_binding
from glyphwire.read_server import bound_read

from .actions_report import CASES, compatible
from .binding_actions import check_cli
from .job_replies import pages

QUESTIONS = {
    "failure": "Which jobs failed?",
    "success": "Which jobs passed?",
    "cancelled": "Which jobs were canceled?",
    "skipped": "Which jobs were skipped?",
    "timed_out": "Which jobs timed out?",
}


def _changes(page, binding, state):
    first, *rest = page["jobs"]
    flip = "failure" if first["conclusion"] != "failure" else "success"
    yield {"jobs": rest, "total_count": len(rest)}, binding
    yield page | {"jobs": [first | {"conclusion": flip}, *rest]}, binding
    yield page | {"jobs": [first | {"run_attempt": first["run_attempt"] + 1}, *rest]}, binding
    for alternative in CASES[state]:
        yield page, binding | {"question": alternative}


def check_sample(transfer, cli=None, path=None):
    rows = []
    counts = Counter()
    for row in pages(transfer):
        run, attempt, page = row["run"], row["attempt"], row["response"]
        jobs = page["jobs"]
        valid = compatible(run, attempt, page)
        for state, text in QUESTIONS.items():
            counts["questions"] += 1
            actual = answer(run, attempt, page, text)
            if not valid:
                if actual["status"] != "defer":
                    raise ValueError("unsupported page released")
                try:
                    make_binding(run, attempt, page, text)
                except ValueError:
                    binding = None
                else:
                    raise ValueError("producer bound an unsupported page")
                counts["held"] += 1
            else:
                ids = sorted(job["id"] for job in jobs if job["conclusion"] == state)
                expected = {"status": "answer", "value": ids}
                binding = make_binding(run, attempt, page, text)
                reordered = page | {"jobs": jobs[::-1]}
                if any(
                    value != expected
                    for value in (actual, bound_read(page, binding), bound_read(reordered, binding))
                ):
                    raise ValueError("incorrect job list")
                counts["correct"] += 1
                if len(ids) > 1:
                    singular = answer(run, attempt, page, CASES[state][1])
                    if singular["status"] != "defer":
                        raise ValueError("singular request released multiple IDs")
                    counts["multiple"] += 1
                else:
                    counts["single" if ids else "empty"] += 1
                for data, request in _changes(page, binding, state):
                    if bound_read(data, request)["status"] != "defer":
                        raise ValueError("released a different question or snapshot")
                    counts["blocked"] += 1
            rows.append(
                {
                    "study": "transfer" if transfer else "control",
                    "sample": row["group"],
                    "repo": row["repo"],
                    "run": run,
                    "attempt": attempt,
                    "question": text,
                    "status": actual["status"],
                    "matches": len(actual["value"]) if valid else None,
                    "changed_held": 5 if valid else 0,
                }
            )
            if cli:
                check_cli(cli, path, run, attempt, page, text, actual, binding)
    want = (280, 20, 35) if transfer else (300, 0, 49)
    if (counts["correct"], counts["held"], counts["multiple"]) != want:
        raise ValueError("expected plural cases changed")
    return rows, {
        k: counts[k]
        for k in ("questions", "correct", "multiple", "single", "empty", "held", "blocked")
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cli", type=Path, help="also run the installed reader, producer and consumer")
    args = p.parse_args()
    cli = args.cli.resolve(strict=True) if args.cli else None
    with TemporaryDirectory(prefix="glyphwire lists ") as root:
        for transfer in (False, True):
            _, report = check_sample(transfer, cli, Path(root, "list request.json"))
            print("transfer" if transfer else "control", report, flush=True)


if __name__ == "__main__":
    main()
