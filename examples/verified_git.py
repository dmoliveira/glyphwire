"""Four read-only questions about two pinned commits in a trusted local repository."""

import argparse
import json
import os
import re
import subprocess
import tempfile

from glyphwire import ReadMenu

OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
PATH = re.compile(rb"[A-Za-z0-9_][A-Za-z0-9_./@+-]{0,127}")
QUERIES = {
    "paths": {"select": "path", "where": {"changed": True}, "mode": "count"},
    "tests": {"select": "path", "where": {"test": True}, "mode": "set"},
    "added_py": {"select": "path", "where": {"py": True, "status": "A"}, "mode": "count"},
    "changed_py": {
        "select": "path",
        "where": {"py": True},
        "optional": {"status": "M"},
        "mode": "set",
    },
}
MAX_VIEW = 8 * 1024 * 1024


def git(*args):
    """No user-supplied options, pager, automatic object fetch or shell."""
    env = dict(
        os.environ,
        GIT_ALLOW_PROTOCOL="",
        GIT_NO_LAZY_FETCH="1",
        GIT_OPTIONAL_LOCKS="0",
        GIT_TERMINAL_PROMPT="0",
    )
    with tempfile.TemporaryFile() as out:
        subprocess.run(
            ["git", "--no-pager", "--no-replace-objects", *args],
            env=env,
            stdout=out,
            stdin=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=30,
            check=True,
        )
        if out.tell() > MAX_VIEW:
            raise ValueError("oversize Git view")
        out.seek(0)
        return out.read()


def commit(oid):
    if not OID.fullmatch(oid):
        raise ValueError("supply a full object ID")
    if git("cat-file", "-t", oid) != b"commit\n":
        raise ValueError("expected commit")
    return oid


def records(view):
    if not view:
        return []
    if not view.endswith(b"\0"):
        raise ValueError("partial output")
    return view[:-1].split(b"\0")


def tree(oid):
    result = {}
    for record in records(git("ls-tree", "-r", "-z", "--full-tree", commit(oid), "--")):
        head, path = record.split(b"\t", 1)
        mode, kind, token = head.split(b" ")
        if (
            path in result
            or not path
            or (mode, kind)
            not in {
                (b"100644", b"blob"),
                (b"100755", b"blob"),
                (b"120000", b"blob"),
                (b"160000", b"commit"),
            }
            or len(token) != len(oid)
            or not OID.fullmatch(token.decode("ascii"))
        ):
            raise ValueError("unsupported tree")
        result[path] = (mode, kind, token)
    return result


def status_map(before, after):
    """Derive changes without using the diff output."""
    changes = {}
    for p in before.keys() | after.keys():
        if p not in before:
            changes[p] = b"A"
        elif p not in after:
            changes[p] = b"D"
        elif before[p] != after[p]:
            # Modes 100644 and 100755 both describe regular files.
            changes[p] = b"M" if before[p][0][:3] == after[p][0][:3] else b"T"
    return changes


def diff(left, right):
    parts = records(
        git(
            "diff-tree",
            "-r",
            "--no-commit-id",
            "--name-status",
            "-z",
            "--no-ext-diff",
            "--no-color",
            "--no-renames",
            "--no-relative",
            "--no-textconv",
            "--ignore-submodules=none",
            commit(left),
            commit(right),
            "--",
        )
    )
    return list(zip(parts[::2], parts[1::2], strict=True))


def checked_answers(delivery, inventory, *, indexed=True):
    if not 1 <= len(delivery) == len(inventory) <= 4096:
        raise ValueError("empty or inconsistent snapshot")
    # The host owns this exact bijection. A model never supplies an index.
    names = sorted(inventory)
    slots = {name: i for i, name in enumerate(names)}
    seen = set()
    rows = []
    for status, path in delivery:
        if (
            status not in (b"A", b"D", b"M", b"T")
            or inventory.get(path) != status
            or path in seen
            or not 1 <= len(path) <= 1024
            or not path.decode("utf-8").isprintable()
            or b"\\" in path
            or (not indexed and not PATH.fullmatch(path))
            or any(segment in (b"", b".", b"..") for segment in path.split(b"/"))
        ):
            raise ValueError("inconsistent or unsupported path")
        seen.add(path)
        rows.append(
            {
                "path": slots[path] if indexed else path.decode("ascii"),
                "status": status.decode("ascii"),
                "changed": True,
                "test": path.startswith(b"tests/"),
                "py": path.endswith(b".py"),
            }
        )
    # All keys in one ReadMenu must have the same type of answer.
    verified = {}
    for mode in ("count", "set"):
        queries = {k: q for k, q in QUERIES.items() if q["mode"] == mode}
        menu = ReadMenu({"complete": True, "queries": queries, "rows": rows})
        for key in menu.keys:
            reply = menu.resolve([key])
            if indexed and mode == "set" and reply["status"] == "answer":
                reply["value"] = [names[i].decode("utf-8") for i in reply["value"]]
            verified[key] = reply
    return verified


def answer(left, right, question):
    try:
        inventory = status_map(tree(left), tree(right))
        return checked_answers(diff(left, right), inventory).get(
            question, {"status": "defer", "reason": "unbound"}
        )
    except (ValueError, OSError, subprocess.SubprocessError):
        return {"status": "defer", "reason": "source"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("left", help="Full base commit ID")
    p.add_argument("right", help="Full target commit ID")
    p.add_argument("question", choices=QUERIES)
    args = p.parse_args()
    # Display exactly the validated result. Never execute or reopen a returned path.
    print(json.dumps(answer(args.left, args.right, args.question), separators=(",", ":")))


if __name__ == "__main__":
    main()
