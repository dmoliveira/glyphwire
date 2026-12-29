"""Frozen code-navigation requests and an independent source check for the Git test."""

import argparse
import ast
import json
import subprocess

from glyphwire import Action, compact

from .agent import HOLD
from .git_tool import REV, SCOPES, SNAPSHOT, SOURCE, search, serialize
from .tasks import Task, handles

SEED = 19517
# Six exact names, three descriptions and three absent names per scope.
# Questions about the job of a definition are manually labelled and contestable.
QUESTIONS = {
    "encoding": (
        ("Action", "unpack", "_matrix", "preprocess", "expand_columns", "Selection"),
        (
            ("Which function converts an action to its compact representation?", "encode"),
            ("Which function builds a tokenizer counter?", "counter"),
            ("Which class holds a selected encoding and its cost?", "Choice"),
        ),
        ("read_config", "encode_stream", "CommandParser"),
    ),
    "adapters": (
        ("resource_root", "_empty", "predicate", "_pump", "FilteredRequest", "checked_table"),
        (
            ("Which class tracks requests across the MCP connection?", "Bridge"),
            ("Which function parses the per-tool policy list?", "policies"),
            ("Which function filters the body of an outbound chat request?", "filter_request"),
        ),
        ("write_config", "async_bridge", "remove_plugin"),
    ),
    "formats": (
        ("_decode", "_lines", "expand_compact", "restore_labels", "row_choices", "_number"),
        (
            ("Which function reverses the row representation?", "restore_rows"),
            ("Which function produces a table from log lines?", "line_table"),
            ("Which function compresses runs of identical log entries?", "_runs"),
        ),
        ("compress_file", "restore_events", "read_csv"),
    ),
    "analysis": (
        ("read_run", "comparable", "interval_text", "groups", "matched", "saving"),
        (
            ("Which class reuses recorded model replies?", "Replay"),
            ("Which function computes a percentile of the observations?", "percentile"),
            ("Which function writes out the report?", "write"),
        ),
        ("read_config", "bootstrap_sample", "plot_results"),
    ),
}


def questions(scope):
    direct, described, absent = QUESTIONS[scope]
    exact = "Locate the definition named `{}`."
    return (
        [(exact.format(name), name) for name in direct]
        + list(described)
        + [(exact.format(name), None) for name in absent]
    )


def indexes():
    return json.loads(SNAPSHOT.read_text(encoding="utf-8"))


def cases(n, seed, families, start):
    if (n, seed, list(families), start) != (12, SEED, list(QUESTIONS), 0):
        raise ValueError("use the fixed symbol corpus")
    data = indexes()
    tasks = []
    for scope in families:
        rows = data[scope]
        for i, (question, target) in enumerate(questions(scope)):
            matches = [r["id"] for r in rows if r["name"] == target]
            if (target is not None and len(matches) != 1) or (
                target is None and any("`" + r["name"] + "`" in question for r in rows)
            ):
                raise ValueError("ambiguous source target")
            tasks.append(
                Task(
                    f"{scope}-{i:02}",
                    scope,
                    question + " Return its ID in this index or STOP if absent.",
                    Action("choose", matches[0]) if matches else HOLD,
                    handles(len(rows)),
                    rows,
                )
            )
    return tasks


def warmup():
    rows = indexes()["warm"]
    return Task("warm", "warm", "", HOLD, handles(len(rows)), rows)


def packet(task, arm, count):
    raw = serialize(task.rows, arm == "text")
    return compact(raw, count, format="json").text if arm == "wire" else raw


def check_source():
    recorded = indexes()
    for scope, paths in SCOPES.items():
        observed = search(scope)
        if observed != recorded[scope]:
            raise ValueError(f"changed Git output in {scope}")
        symbols = []
        for path in sorted(paths):
            code = subprocess.check_output(["git", "-C", str(SOURCE), "show", f"{REV}:{path}"])
            for item in ast.parse(code).body:
                if isinstance(item, (ast.FunctionDef, ast.ClassDef)):
                    kind = "class" if isinstance(item, ast.ClassDef) else "def"
                    symbols.append((path, item.lineno, kind, item.name))
        if symbols != [(r["path"], r["line"], r["kind"], r["name"]) for r in observed]:
            raise ValueError(f"Git and Python AST disagree on {scope}")
        print(scope, len(symbols), "locations checked against Git and Python AST", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check-source", action="store_true", required=True)
    p.parse_args()
    check_source()
