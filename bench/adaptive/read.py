"""Local fixed-query control. Read six exact Git paths over eight first-parent steps."""

import argparse
import re
import subprocess
from pathlib import Path

from bench.windows.codec import WIDTH
from glyphwire._json import dump

from .study import packet


def oid(text):
    if type(text) is not str or not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", text):
        raise ValueError("expected a full lowercase Git object ID")
    return text


def check_names(names):
    if type(names) is not list or len(names) != 6:
        raise ValueError("expected six paths in request order")
    for name in names:
        if (
            type(name) is not str
            or "\0" in name
            or len(name.encode()) > 4096
            or any(part in ("", ".", "..") for part in name.split("/"))
        ):
            raise ValueError("expected literal repository-relative paths")
    if len(set(names)) != len(names):
        raise ValueError("duplicate path")


def evaluate(names, snapshots, base):
    """Compare exact file entries. A missing file has no entry. Missing trees are errors."""
    check_names(names)
    if len(snapshots) != WIDTH + 1 or any(type(t) is not dict for t in [base, *snapshots]):
        raise ValueError("incomplete history")
    review, activity = [], []
    result = [[0, 0, 0] for _ in names]
    for i, now in enumerate(snapshots[1:], 1):
        differences = []
        changed = []
        for p, answer in zip(names, result, strict=True):
            if now.get(p) != base.get(p):
                differences.append(p)
                if not answer[0]:
                    answer[0] = i
            if now.get(p) != snapshots[i - 1].get(p):
                changed.append(p)
                answer[1] += 1
                answer[2] = i
        review.append(sorted(differences))
        activity.append(sorted(changed))
    return (names, review, activity), result


def read(repo, names, tip=None, base=None):
    check_names(names)

    def git(*args):
        return subprocess.check_output(
            ["git", "--no-replace-objects", "--no-lazy-fetch", "--literal-pathspecs", *args],
            cwd=repo,
            timeout=20,
        )

    def commit(ref):
        return oid(git("rev-parse", "--verify", ref + "^{commit}").decode().strip())

    def entries(ref):
        result = {}
        for record in git("ls-tree", "-z", "--full-tree", ref, "--", *names).split(b"\0"):
            if not record:
                continue
            entry, path = record.split(b"\t", 1)
            if entry.split()[1] != b"tree" and path.decode() in names:
                result[path.decode()] = entry
        return result

    end = commit("HEAD" if tip is None else oid(tip))
    start = commit(end + "~8" if base is None else oid(base))
    refs = git("rev-list", "--first-parent", "-9", end).decode().splitlines()[::-1]
    if len(refs) != WIDTH + 1 or refs[-1] != end:
        raise ValueError("need nine consecutive snapshots")
    snapshots = [entries(oid(ref)) for ref in refs]
    origin = snapshots[0] if start == refs[0] else entries(start)
    case, answer = evaluate(names, snapshots, origin)
    return dict(tip=end, base=start, steps=refs[1:], paths=names, answer=answer), case


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--tip", help="full commit ID, defaults to HEAD")
    parser.add_argument(
        "--base", help="full comparison commit ID, defaults to the first step's parent"
    )
    parser.add_argument(
        "--format", choices=["answer", "filtered", "bits", "adaptive"], default="answer"
    )
    parser.add_argument("paths", nargs=6)
    args = parser.parse_args()
    try:
        record, case = read(args.repo, args.paths, args.tip, args.base)
        print(dump(record) if args.format == "answer" else packet(case, args.format)[1])
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
