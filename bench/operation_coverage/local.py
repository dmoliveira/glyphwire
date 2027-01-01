"""Opt-in, local-only tool mention counts. Never print command text or identifiers."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

PATTERNS = {
    "format": r"\b(?:ruff\s+format|prettier|cargo\s+fmt|gofmt|black\s+[-.\w]|swiftformat)\b",
    "import_check": r"\b(?:isort|ruff\s+check[^\n]{0,100}--select\s+[A-Z,]*(?:I|F401))\b",
    "type_check": r"\b(?:mypy|pyright|tsc|vue-tsc|cargo\s+check|typecheck)\b",
    "dependency_query": r"\b(?:(?:npm|pnpm|yarn)\s+(?:ls|list|view|why|outdated)|(?:uv\s+)?pip\s+(?:show|list|freeze)|cargo\s+(?:tree|metadata)|uv\s+tree)\b",
    "lint": r"\b(?:ruff\s+check|eslint|clippy|pylint|flake8)\b",
}


def count(paths):
    calls = Counter()
    sessions = Counter()
    for p in paths:
        seen = set()
        with p.open() as stream:
            for line in stream:
                if "tool_call" not in line and "function_call" not in line:
                    continue
                try:
                    r = json.loads(line).get("payload", {})
                except json.JSONDecodeError:
                    continue
                if r.get("type") == "custom_tool_call" and r.get("name") == "exec":
                    text = r.get("input", "")
                elif r.get("type") == "function_call" and r.get("name") == "exec_command":
                    text = r.get("arguments", "")
                else:
                    continue
                tags = {k for k, v in PATTERNS.items() if re.search(v, text)}
                if tags:
                    tags.add("any")
                tags.add("total")
                calls.update(tags)
                seen.update(tags)
        sessions.update(seen)
    return dict(
        files=len(paths), sessions=dict(sorted(sessions.items())), calls=dict(sorted(calls.items()))
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--limit", type=int, default=150)
    opts = parser.parse_args()
    if opts.limit < 1:
        parser.error("positive limit required")
    print(
        json.dumps(
            count(sorted(opts.folder.glob("*/*/*/rollout*.jsonl"), reverse=True)[: opts.limit]),
            indent=2,
        )
    )
