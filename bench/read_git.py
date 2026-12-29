"""Check real file changes against two Git views and replay deliberate delivery faults."""

import argparse
import json
from collections import Counter
from pathlib import Path

from examples.verified_git import QUERIES, checked_answers, diff, git, status_map, tree

LAST = "fec26c016e5cf3467cb3e8176177bb60732581a4"
OUTPUT = Path("results/reads/git.json")
FAULTS = ("omitted", "changed", "duplicate", "invented")


def archive():
    history = git("rev-list", "--first-parent", "--reverse", LAST, "--").decode().splitlines()
    if len(history) != 65 or history[-1] != LAST:
        raise ValueError("Use a full checkout with Glyphwire's 0.3.0 history")
    old = tree(history[0])
    for left, right in zip(history[:-1], history[1:], strict=True):
        new = tree(right)
        entries = diff(left, right)
        reference = status_map(old, new)
        yield {
            "base": left,
            "head": right,
            "delivered": [[s.decode("ascii"), p.decode("ascii")] for s, p in entries],
            "expected": {
                p.decode("ascii"): s.decode("ascii") for p, s in sorted(reference.items())
            },
        }
        old = new


def expected(changes):
    """Interpret the published questions directly on distinct paths from the trees."""
    tests = sorted(p for p in changes if p.split(b"/")[0] == b"tests" and b"/" in p)
    python = sorted(p for p in changes if p[-3:] == b".py")
    modified = [p for p in python if changes[p] == b"M"]

    def values(paths):
        return [p.decode("ascii") for p in paths] if len(paths) <= 128 else None

    return {
        "paths": len(changes),
        "tests": values(tests),
        "added_py": sum(changes[p] == b"A" for p in python),
        "changed_py": values(python) if modified == python else None,
    }


def variants(rows):
    s, path = rows[0]
    phantom = b"glyphwire_invented_74261.py"
    if any(p == phantom for _, p in rows):
        raise ValueError("unexpected fixture collision")
    return {
        "omitted": rows[1:],
        "changed": [(b"A" if s != b"A" else b"D", path), *rows[1:]],
        "duplicate": [*rows, rows[0]],
        "invented": [*rows, (b"A", phantom)],
    }


def decide(rows, changes, indexed=True):
    try:
        return checked_answers(rows, changes, indexed=indexed)
    except ValueError:
        return None


def evaluate(items, indexed=True):
    if (
        len(items) != 64
        or items[-1]["head"] != LAST
        or any(a["head"] != b["base"] for a, b in zip(items[:-1], items[1:], strict=True))
    ):
        raise ValueError("broken history")
    counts = {q: Counter(correct=0, wrong=0, necessary=0, avoidable=0) for q in QUERIES}
    faults = {k: Counter(rejected=0, accepted=0) for k in FAULTS}
    sources = Counter(accepted=0, unsupported=0, empty=0, entries=0, reordered=0)
    for row in items:
        changes = {p.encode(): s.encode() for p, s in row["expected"].items()}
        rows = [(s.encode(), p.encode()) for s, p in row["delivered"]]
        if sorted(rows) != sorted((s, p) for p, s in changes.items()):
            raise ValueError("original Git views disagree")
        answers = decide(rows, changes, indexed)
        if decide(rows[::-1], changes, indexed) != answers:
            raise ValueError("order matters")
        sources["entries"] += len(rows)
        if not rows:
            sources["empty"] += 1
        elif answers is None:
            sources["unsupported"] += 1
        else:
            sources["accepted"] += 1
            sources["reordered"] += int(rows[::-1] != rows)
        truth = expected(changes)
        for q, c in counts.items():
            if answers is None or answers[q]["status"] == "defer":
                c["necessary" if truth[q] is None else "avoidable"] += 1
            elif answers[q] == {"status": "answer", "value": truth[q]}:
                c["correct"] += 1
            else:
                c["wrong"] += 1
        if rows:
            for k, broken in variants(rows).items():
                faults[k][
                    "rejected" if decide(broken, changes, indexed) is None else "accepted"
                ] += 1
    return dict(sources=sources, methods=counts, faults=faults, snapshots=items)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--live", action="store_true", help="verify again with local full Git history")
    p.add_argument("--write", action="store_true", help="record original observations")
    args = p.parse_args()
    if args.write and (OUTPUT.exists() or not args.live):
        p.error("only collect a new archive in an empty location with --live")
    items = list(archive()) if args.live else json.loads(OUTPUT.read_text())["snapshots"]
    plain = evaluate(items, False)
    baseline = {k: v for k, v in plain.items() if k != "snapshots"}
    if baseline != json.loads(OUTPUT.with_name("git-names.json").read_text()):
        raise ValueError("literal path results changed")
    results = evaluate(items)
    if args.write:
        OUTPUT.write_text(json.dumps(results, indent=2) + "\n")
    if results != json.loads(OUTPUT.read_text()):
        raise ValueError("Git evidence changed")
    print(json.dumps({k: v for k, v in results.items() if k != "snapshots"}, indent=2))
    if any(row["wrong"] for row in results["methods"].values()) or any(
        row["accepted"] for row in results["faults"].values()
    ):
        raise ValueError("false reply or accepted fault")


if __name__ == "__main__":
    main()
