"""Collect only the numeric fields and outcomes needed to replay public workflow jobs."""

import argparse
import json
import os
import subprocess
from pathlib import Path

from glyphwire._json import dump

PROJECTS = ("psf/requests", "pallets/flask", "pytest-dev/pytest")
TRANSFER_PROJECTS = ("pypa/pip", "psf/black", "pallets/werkzeug")
LIST_PROJECTS = ("rust-lang/cargo", "eslint/eslint", "cli/cli")
SETS = {"completed": 12, "failure": 8}
PILOT = 52362450970
FIELDS = ("id", "run_id", "run_attempt", "status", "conclusion")


def request(repo, path):
    if repo not in (*PROJECTS, *TRANSFER_PROJECTS, *LIST_PROJECTS) or not path.startswith(
        "actions/runs"
    ):
        raise ValueError("unknown public source")
    return json.loads(
        subprocess.check_output(
            ["gh", "api", "--hostname", "github.com", "--method", "GET", f"repos/{repo}/{path}"],
            env=dict(os.environ, GH_PROMPT_DISABLED="1"),
            timeout=90,
        )
    )


def select(projects=PROJECTS):
    chosen = []
    for project in projects:
        seen = {PILOT}
        for status, limit in SETS.items():
            query = f"actions/runs?status={status}&per_page=50"
            if status == "completed":
                query += "&event=push"
            data = request(project, query)
            n = 0
            for run in data["workflow_runs"]:
                if run["id"] in seen:
                    continue
                if run["status"] != "completed" or (
                    status == "failure" and run["conclusion"] != "failure"
                ):
                    raise ValueError("unexpected workflow status")
                seen.add(run["id"])
                chosen.append(
                    dict(repo=project, run=run["id"], attempt=run["run_attempt"], group=status)
                )
                n += 1
                if n == limit:
                    break
            print(project, status, n, flush=True)
    return chosen


def fetch(choice):
    repo, run, attempt = choice["repo"], choice["run"], choice["attempt"]
    if type(run) is not int or type(attempt) is not int or run <= 0 or attempt <= 0:
        raise ValueError("bad IDs")
    page = request(repo, f"actions/runs/{run}/attempts/{attempt}/jobs?per_page=100")
    jobs = [{k: r.get(k) for k in FIELDS} for r in page["jobs"]]
    return choice | {"response": {"total_count": page["total_count"], "jobs": jobs}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--transfer", action="store_true", help="use the second group of repositories"
    )
    group.add_argument("--lists", action="store_true", help="select the three new list projects")
    args = parser.parse_args()
    projects = LIST_PROJECTS if args.lists else TRANSFER_PROJECTS if args.transfer else PROJECTS
    path = args.output
    if not path.resolve().is_relative_to(Path("runs").resolve()):
        parser.error("save runs under runs/")
    path.mkdir(parents=True, exist_ok=True)
    manifest = path / "selected.json"
    if not manifest.exists():
        manifest.write_text(dump(select(projects)) + "\n")
    choices = json.loads(manifest.read_text())
    if set(r["repo"] for r in choices) != set(projects):
        raise ValueError("different sample")
    raw = path / "attempts.jsonl"
    prefix = [json.loads(s) for s in raw.read_text().splitlines()] if raw.exists() else []
    if [dict((k, v) for k, v in r.items() if k != "response") for r in prefix] != choices[
        : len(prefix)
    ]:
        raise ValueError("selection changed")
    with raw.open("a", buffering=1) as stream:
        for i, item in enumerate(choices[len(prefix) :], len(prefix) + 1):
            stream.write(dump(fetch(item)) + "\n")
            print(i, item["repo"], item["group"], flush=True)
    print("RECEIVED", len(choices))


if __name__ == "__main__":
    main()
