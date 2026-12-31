"""Fresh public job pages, limited to the same numeric fields and conclusions."""

import argparse
import hashlib
import json
import subprocess
from collections import Counter
from random import Random

from bench.actions_sample import FIELDS
from glyphwire._json import dump

from .check import FRESH, NEGATIVES
from .compiled import bind
from .study import RUNS
from .tasks import ROOT, expected, recognize, release

PROJECTS = ("python/cpython", "nodejs/node", "astral-sh/ruff")
NAME = "transfer.jsonl"
DIGEST = "6ce73ef88e30b5f9bddcdd8149945448d5d2742005e76b38fc01464a30d6c5e4"


def get(repo, path):
    raw = subprocess.check_output(
        [
            "gh",
            "api",
            "--hostname",
            "github.com",
            "--method",
            "GET",
            f"repos/{repo}/actions/runs{path}",
        ],
        timeout=60,
    )
    return json.loads(raw)


def collect():
    RUNS.mkdir(parents=True, exist_ok=True)
    manifest = RUNS / "transfer-manifest.json"
    if not manifest.exists():
        plan = []
        for repo in PROJECTS:
            seen = set()
            for group in ("completed", "failure"):
                path = f"?status={group}&per_page=50"
                if group == "completed":
                    path += "&event=push"
                selected = 0
                for row in get(repo, path)["workflow_runs"]:
                    if row["id"] in seen:
                        continue
                    if row["status"] != "completed" or (
                        group == "failure" and row["conclusion"] != "failure"
                    ):
                        raise ValueError("unexpected status")
                    seen.add(row["id"])
                    plan.append(
                        dict(repo=repo, run=row["id"], attempt=row["run_attempt"], group=group)
                    )
                    selected += 1
                    if selected == 5:
                        break
                if selected != 5:
                    raise ValueError("short public sample")
        manifest.write_text(dump(plan))
    plan = json.loads(manifest.read_bytes())
    path = RUNS / NAME
    done = [json.loads(line) for line in path.read_bytes().splitlines()] if path.exists() else []
    if [{k: v for k, v in row.items() if k != "response"} for row in done] != plan[: len(done)]:
        raise ValueError("manifest changed")
    with path.open("a", buffering=1) as stream:
        for item in plan[len(done) :]:
            run, attempt = item["run"], item["attempt"]
            if item["repo"] not in PROJECTS or any(
                type(n) is not int or n < 1 for n in (run, attempt)
            ):
                raise ValueError("invalid run")
            page = get(item["repo"], f"/{run}/attempts/{attempt}/jobs?per_page=100")
            jobs = [{key: job.get(key) for key in FIELDS} for job in page["jobs"]]
            stream.write(
                dump(item | {"response": dict(total_count=page["total_count"], jobs=jobs)}) + "\n"
            )
            print(item["repo"], len(jobs), flush=True)


def groups(row):
    items = [(s, q) for s, questions in FRESH.items() for q in questions] + [
        ("hold", q) for q in NEGATIVES
    ]
    Random(row["run"]).shuffle(items)
    for i in range(0, len(items), 6):
        group = items[i : i + 6]
        yield group


def check(path):
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if path.parent == ROOT and digest != DIGEST:
        raise ValueError("changed workflow archive")
    print("digest", digest)
    rows = [json.loads(line) for line in raw.splitlines()]
    if len({r["run"] for r in rows}) != 30 or Counter((r["repo"], r["group"]) for r in rows) != {
        (p, g): 5 for p in PROJECTS for g in ("completed", "failure")
    }:
        raise ValueError("wrong sample")
    counts = Counter()
    for row in rows:
        counts["jobs"] += len(row["response"]["jobs"])
        for group in groups(row):
            queries = tuple(q for _, q in group)
            batch = bind(row, queries)
            answers = batch.verify(batch.vector, queries, row["response"])
            for (s, q), candidate, result in zip(group, batch.states, answers, strict=True):
                want = expected(row, s)
                old = release(row, q, recognize(q) or "hold")
                if candidate not in (None, s) or any(
                    v is not None and v != want for v in (old, result)
                ):
                    raise ValueError("wrong release")
                counts["baseline"] += old is not None
                counts["returned"] += result is not None
                counts["empty"] += result == []
                counts["eligible"] += want is not None
                counts["unsupported"] += s == "hold"
                counts["unavailable"] += s != "hold" and want is None
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.fetch:
        collect()
    check((RUNS if args.fetch else ROOT) / NAME)
