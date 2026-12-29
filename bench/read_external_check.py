"""Post-study check with Git's own path filters. Only read the pinned public commits."""

import argparse
import json
from collections import Counter

from examples.verified_git import git

from .read_external import OUT, SITES, N, public_history, validate


def files(parent, commit, kind=None):
    options = [
        "diff",
        "--name-only",
        "--no-renames",
        "--no-ext-diff",
        "--no-textconv",
        "--no-relative",
        "--ignore-submodules=none",
        "-z",
    ]
    if kind:
        options.append("--diff-filter=" + kind)
    output = git(*options, parent, commit, "--", *(("*.py",) if kind else ()))
    paths = output.split(b"\0")
    if paths[-1] or any(not p for p in paths[:-1]) or len(set(paths)) != len(paths):
        raise ValueError("partial or invalid path inventory")
    return set(paths[:-1])


def check(commit, d):
    raw = git(
        "log", "--format=%H:%P", "--first-parent", "--no-show-signature", "-100", commit, "--"
    )
    rows = raw.decode("ascii").splitlines()
    if len(rows) != N:
        raise ValueError("incomplete control")
    hits = Counter(paths=0, tests=0, added_py=0, changed_py=0)
    unresolved = entries = empty = 0
    for line in rows:
        target, parents = line.split(":")
        parent = parents.split()[0]
        if target != commit:
            raise ValueError("inconsistent revision chain")
        all_paths = files(parent, commit)
        added = files(parent, commit, "A")
        other = files(parent, commit, "ADT")
        py = {p for p in all_paths if p.endswith(b".py")}
        if not added <= other <= py:
            raise ValueError("inconsistent pathspec")
        entries += len(all_paths)
        empty += int(not all_paths)
        hits.update(
            paths=int(bool(all_paths)),
            tests=int(any(p.startswith(b"tests/") for p in all_paths)),
            added_py=int(bool(added)),
            changed_py=int(bool(py) and not other),
        )
        unresolved += int(bool(other))
        commit = parent
    expected = d["indexed"]["methods"]
    if (
        commit != d["first"]
        or entries != d["entries"]
        or empty != d["empty"]
        or any(expected[k]["positive"] != n for k, n in hits.items())
        or unresolved != expected["changed_py"]["needed"]
    ):
        raise ValueError("direct Git check disagrees")
    return dict(entries=entries, nonempty=dict(hits), unresolved=unresolved)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--fetch", action="store_true", required=True, help="fetch the three public histories"
    )
    p.parse_args()
    data = json.loads(OUT.read_text())
    validate(data)
    for project in SITES:
        with public_history(project) as commit:
            print(project, check(commit, data["projects"][project]), flush=True)


if __name__ == "__main__":
    main()
