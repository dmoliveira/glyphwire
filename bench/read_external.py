"""Repeat the frozen Git questions on three pinned histories without executing project code."""

import argparse
import hashlib
import json
import os
import subprocess
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from examples.verified_git import QUERIES, diff, git, status_map, tree

from .read_git import decide, variants

SITES = {
    "psf/requests": ("v2.32.5", "b25c87d7cb8d6a18a37fa12442b5f883f9e41741"),
    "pallets/flask": ("3.1.2", "2c1b30d0503cfb064f1cb252e6614a06915a362a"),
    "pytest-dev/pytest": ("8.4.2", "bfae4224fd554d3d7f2c277a4cc092b6ec6af3ae"),
}
PINS = {
    "examples/verified_git.py": "096b6509504a8a04afd8420f8ae918f787fb8f4868c64655516c343f4eb5a112",
    "glyphwire/reads.py": "91b514432ade621a63408638cd8e8f46d2c45d3142d062d2503e82160a7fd577",
}
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/reads/external.json"
N = 100


@contextmanager
def public_history(project):
    # Remote choices and commit IDs are constants. Never check out project files.
    tag, oid = SITES[project]
    with TemporaryDirectory(prefix="glyphwire-public-") as name:
        home = Path(name)
        old = Path.cwd()
        prior = os.environ.copy()
        try:
            for k in list(os.environ):
                if k.startswith("GIT_") or k in ("SSH_AUTH_SOCK", "GH_TOKEN", "GITHUB_TOKEN"):
                    del os.environ[k]
            os.environ.update(
                HOME=name,
                XDG_CONFIG_HOME=name,
                GIT_CONFIG_NOSYSTEM="1",
                GIT_CONFIG_GLOBAL=os.devnull,
                GIT_TERMINAL_PROMPT="0",
                GIT_ALLOW_PROTOCOL="https",
            )
            subprocess.run(
                [
                    "git",
                    "-c",
                    "credential.helper=",
                    "clone",
                    "--bare",
                    "--quiet",
                    "--depth=160",
                    "--no-tags",
                    "--filter=blob:none",
                    "--single-branch",
                    "--branch",
                    tag,
                    "https://github.com/" + project + ".git",
                    "objects.git",
                ],
                cwd=home,
                check=True,
                timeout=240,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            os.chdir(home / "objects.git")
            if git("rev-parse", "HEAD").strip().decode() != oid:
                raise ValueError("unexpected public revision")
            yield oid
        finally:
            os.chdir(old)
            os.environ.clear()
            os.environ.update(prior)


def oracle(left, right):
    # Byte paths in the two trees. Do not call the tested status or menu code here.
    paths = sorted(p for p in set(left) | set(right) if left.get(p) != right.get(p))
    py = [p for p in paths if p[-3:] == b".py"]

    def family(info):
        return int(info[0], 8) & 0o170000

    matches = [p for p in py if p in left and p in right and family(left[p]) == family(right[p])]
    return {
        "paths": len(paths),
        "tests": [p for p in paths if p.partition(b"/")[:2] == (b"tests", b"/")],
        "added_py": len([p for p in py if p not in left]),
        "changed_py": py if matches == py else None,
    }


def grade(want, got):
    if got is None or got.get("status") == "defer":
        return "needed" if want is None else "missed"
    if got.get("status") != "answer" or set(got) != {"status", "value"}:
        return "wrong"
    v = got["value"]
    if type(v) is list and all(type(p) is str for p in v):
        v = [p.encode() for p in v]
    if want is None or type(want) is not type(v) or want != v:
        return "wrong"
    return "positive" if want else "empty"


def summarize(methods, faults):
    total = Counter()
    for r in methods.values():
        if sum(r.values()) != N or any(type(v) is not int or v < 0 for v in r.values()):
            raise ValueError("bad denominators")
        total.update(r)
    useful = total["positive"] + total["empty"]
    answerable = 4 * N - total["needed"]
    return {
        "correct": useful,
        "nonempty": total["positive"],
        "wrong": total["wrong"],
        "answerable": answerable,
        "necessary": total["needed"],
        "avoidable": total["missed"],
        "coverage_pct": round(100 * useful / answerable, 4),
        "passed": total["wrong"] == 0
        and not faults["accepted"]
        and 100 * useful >= 95 * answerable,
    }


def collect(oid):
    history = (
        git("rev-list", "--first-parent", "--max-count=" + str(N + 1), oid, "--")
        .decode()
        .splitlines()
    )
    if len(history) != N + 1 or len(set(history)) != N + 1 or history[0] != oid:
        raise ValueError("incomplete history")
    methods = {
        k: {q: Counter(positive=0, empty=0, wrong=0, needed=0, missed=0) for q in QUERIES}
        for k in ("literal", "indexed")
    }
    faults = {k: Counter(accepted=0, rejected=0) for k in methods}
    previous = tree(oid)
    changed = empty = reordered = 0
    for older, newer in zip(history[1:], history[:-1], strict=True):
        now = tree(older)
        inventory = status_map(now, previous)
        labels = oracle(now, previous)
        rows = diff(older, newer)
        if sorted(rows) != sorted((v, k) for k, v in inventory.items()):
            raise ValueError("inconsistent Git views")
        changed += len(rows)
        empty += int(not rows)
        reordered += int(rows != rows[::-1])
        for name, questions in methods.items():
            indexed = name == "indexed"
            actual = decide(rows, inventory, indexed)
            if actual != decide(rows[::-1], inventory, indexed):
                raise ValueError("order dependence")
            for q, c in questions.items():
                c[grade(labels[q], None if actual is None else actual[q])] += 1
            if rows:
                for broken in variants(rows).values():
                    ok = decide(broken, inventory, indexed) is None
                    faults[name]["rejected" if ok else "accepted"] += 1
        previous = now
    return {
        "last": oid,
        "first": history[-1],
        "pairs": N,
        "empty": empty,
        "entries": changed,
        "order_changed": reordered,
        **{
            k: dict(methods=m, faults=faults[k], score=summarize(m, faults[k]))
            for k, m in methods.items()
        },
    }


def validate(data):
    if data["pins"] != PINS or list(data["projects"]) != list(SITES):
        raise ValueError("incomplete or changed study")
    for p, r in data["projects"].items():
        if r["last"] != SITES[p][1] or r["pairs"] != N:
            raise ValueError("changed Git target")
        for key in ("literal", "indexed"):
            trial = r[key]
            if (
                set(trial["methods"]) != set(QUERIES)
                or sum(trial["faults"].values()) != 4 * (N - r["empty"])
                or summarize(trial["methods"], trial["faults"]) != trial["score"]
            ):
                raise ValueError("inconsistent history score")
        if r["literal"]["score"]["necessary"] != r["indexed"]["score"]["necessary"]:
            raise ValueError("changed oracle")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--fetch",
        action="store_true",
        help="download three fixed public Git histories and repeat the checks",
    )
    p.add_argument("--write", action="store_true", help="save the first complete collection only")
    args = p.parse_args()
    if args.write and (not args.fetch or OUT.exists()):
        p.error("the original target must be empty for first collection")
    if args.fetch:
        for file, digest in PINS.items():
            if hashlib.sha256((ROOT / file).read_bytes()).hexdigest() != digest:
                raise ValueError("use the frozen evaluator checkout")
        data = {"pins": PINS, "projects": {}}
        for project in SITES:
            print("Checking", project, flush=True)
            with public_history(project) as revision:
                data["projects"][project] = collect(revision)
            print(project, data["projects"][project]["indexed"]["score"], flush=True)
        validate(data)
        if args.write:
            OUT.write_text(json.dumps(data, indent=2) + "\n")
        if data != json.loads(OUT.read_text()):
            raise ValueError("collected metadata changed")
    data = json.loads(OUT.read_text())
    validate(data)
    for k, r in data["projects"].items():
        print(k, {m: r[m]["score"] for m in ("literal", "indexed")})


if __name__ == "__main__":
    main()
