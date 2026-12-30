"""Check every archived Actions question and producer binding. Optionally test an installed CLI."""

import argparse
import json
import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire._json import dump
from glyphwire.job_page import answer, make_binding
from glyphwire.read_server import bound_read

from .actions_report import CASES, compatible, oracle
from .job_replies import pages


def check_cli(cli, path, run, attempt, page, text, display, binding):
    def invoke(*options, code=0):
        result = subprocess.run(
            [cli, "read", *options],
            input=dump(page).encode(),
            capture_output=True,
            timeout=60,
            cwd=path.parent,
        )
        if result.returncode != code or (code and result.stdout):
            raise ValueError(f"unexpected exit or output on {run}/{attempt} {text}")
        return None if code else json.loads(result.stdout)

    args = ["--actions", str(run), str(attempt), "--ask", text]
    if (
        invoke(*args) != display
        or invoke(*args, "--make-binding", code=0 if binding else 2) != binding
    ):
        raise ValueError("installed reader or producer disagrees")
    if binding:
        path.write_text(dump(binding))
        if invoke("--bind", path) != display:
            raise ValueError("installed consumer disagrees")


def check_sample(transfer, cli, path):
    counts = Counter()
    for row in pages(transfer):
        run, attempt, page = row["run"], row["attempt"], row["response"]
        valid = compatible(run, attempt, page)
        for state, questions in CASES.items():
            for mode, text in enumerate(questions):
                expected = oracle(page["jobs"], state, mode) if valid else None
                result = answer(run, attempt, page, text)
                if expected is None:
                    if result["status"] != "defer":
                        raise ValueError("unavailable or ambiguous read released")
                    counts["held"] += 1
                    try:
                        make_binding(run, attempt, page, text)
                    except ValueError:
                        binding = None
                    else:
                        raise ValueError("emitted binding for unavailable read")
                else:
                    binding = make_binding(run, attempt, page, text)
                    jobs = page["jobs"]
                    reversed_page = page | {"jobs": list(reversed(jobs))}
                    if any(
                        dump(value) != dump(expected)
                        for value in (
                            result,
                            bound_read(page, binding),
                            bound_read(reversed_page, binding),
                        )
                    ):
                        raise ValueError("job result differs from independent count or ID")
                    counts["correct"] += 1
                    # A missing row with an adjusted count could otherwise escape a length check.
                    shortened = {"jobs": jobs[1:], "total_count": len(jobs) - 1}
                    if bound_read(shortened, binding)["status"] != "defer":
                        raise ValueError("incomplete page released")
                    counts["changed_held"] += 1
                if cli:
                    check_cli(cli, path, run, attempt, page, text, result, binding)
                    counts["processes"] += 2 + int(binding is not None)
    n = 525 if transfer else 551
    if (counts["correct"], counts["changed_held"], counts["held"]) != (n, n, 600 - n):
        raise ValueError("workflow binding totals changed")
    return counts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--cli", type=Path, help="also run a specific trusted executable on every record"
    )
    args = p.parse_args()
    cli = args.cli.resolve(strict=True) if args.cli else None
    with TemporaryDirectory(prefix="glyphwire actions ") as root:
        for transfer in (False, True):
            counts = check_sample(transfer, cli, Path(root, "trusted question.json"))
            print("transfer" if transfer else "control", dict(counts), flush=True)


if __name__ == "__main__":
    main()
