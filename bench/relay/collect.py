"""Optional collection of aggregate public CI outcomes. No job names, steps or logs."""

import json
import os
import subprocess
from pathlib import Path

from glyphwire._json import dump

PROJECTS = ("astral-sh/ruff", "django/django", "numpy/numpy")
LIMITS = {"push": 12, "failure": 8}
ROOT = Path("runs/relay")


def read(project, suffix):
    if project not in PROJECTS:
        raise ValueError("source")
    return json.loads(
        subprocess.check_output(
            [
                "gh",
                "api",
                "--hostname",
                "github.com",
                "--method",
                "GET",
                f"repos/{project}/actions/runs{suffix}",
            ],
            env=dict(os.environ, GH_PROMPT_DISABLED="1"),
            timeout=90,
        )
    )


def select():
    result = []
    for project in PROJECTS:
        seen = set()
        for group, n in LIMITS.items():
            suffix = "status=completed&event=push" if group == "push" else "status=failure"
            raw = read(project, "?per_page=50&" + suffix)
            added = 0
            for r in raw["workflow_runs"]:
                if r["id"] in seen:
                    continue
                if (
                    r["status"] != "completed"
                    or (group == "failure" and r["conclusion"] != "failure")
                    or (group == "push" and r["event"] != "push")
                ):
                    raise ValueError("selection drift")
                result.append(
                    dict(repo=project, group=group, run=r["id"], attempt=r["run_attempt"])
                )
                seen.add(r["id"])
                added += 1
                if added == n:
                    break
    return result


def main():
    ROOT.mkdir(exist_ok=True, parents=True)
    manifest = ROOT / "selection.json"
    if not manifest.exists():
        manifest.write_text(dump(select()) + "\n")
    choices = json.loads(manifest.read_text())
    path = ROOT / "fresh.jsonl"
    prior = [json.loads(s) for s in path.read_text().splitlines()] if path.exists() else []
    if [
        dict((k, v) for k, v in row.items() if k not in ("total", "jobs")) for row in prior
    ] != choices[: len(prior)]:
        raise ValueError("manifest mismatch")
    with path.open("a") as f:
        for i, item in enumerate(choices[len(prior) :], len(prior) + 1):
            run, attempt = item["run"], item["attempt"]
            if type(run) is not int or type(attempt) is not int or min(run, attempt) < 1:
                raise ValueError("identifiers")
            page = read(item["repo"], f"/{run}/attempts/{attempt}/jobs?per_page=100")
            jobs = [
                [j[k] for k in ("id", "run_id", "run_attempt", "status", "conclusion")]
                for j in page["jobs"]
            ]
            print(dump(dict(**item, total=page["total_count"], jobs=jobs)), file=f, flush=True)
            print(i, item["repo"], item["group"], flush=True)


if __name__ == "__main__":
    main()
