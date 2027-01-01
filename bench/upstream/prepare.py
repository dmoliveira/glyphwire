"""Materialize public source and untouched upstream test files from pinned commits."""

import ast
import hashlib
import json
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor

from .catalog import OUT, SITES, TASKS, WORK, read


def git(repo, *args):
    return sp.check_output(["git", "-C", WORK / "repos" / repo, *args])


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def snippet(text, symbol):
    node = ast.parse(text)
    for part in symbol.split("."):
        (node,) = [
            n
            for n in node.body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == part
        ]
    lines = text.splitlines()[node.lineno - 1 : node.end_lineno]
    drop = set()
    if ast.get_docstring(node) is not None:
        doc = node.body[0]
        drop.update(range(doc.lineno, doc.end_lineno + 1))
    drop.update(
        i
        for i, line in enumerate(lines, node.lineno)
        if not line.strip() or line.lstrip().startswith("#")
    )
    return dict(start=node.lineno, body="\n".join(lines), omit=sorted(drop))


def fetch(repo):
    folder = WORK / "repos" / repo
    if not folder.exists():
        sp.run(
            [
                "git",
                "clone",
                "--bare",
                "--quiet",
                "https://github.com/" + SITES[repo][0] + ".git",
                folder,
            ],
            check=True,
        )


def pin(task):
    repo, short, file, symbol, test, keyword = TASKS[task]
    slug, pkg, license_file = SITES[repo]
    revision = read("pins")[task]["fix"] if (OUT / "pins.json").exists() else short
    fix = git(repo, "rev-parse", revision).decode().strip()
    if not fix.startswith(short):
        raise ValueError("unexpected revision")
    parent = git(repo, "rev-parse", fix + "^").decode().strip()
    path = pkg + "/" + file
    before, after, tests, license_text = [
        git(repo, "show", r + ":" + p)
        for r, p in ((parent, path), (fix, path), (fix, test), (parent, license_file))
    ]
    return dict(
        repo=slug,
        parent=parent,
        fix=fix,
        source=path,
        symbol=symbol,
        test=test,
        selection=keyword,
        before=sha(before),
        after=sha(after),
        tests=sha(tests),
        license_file=license_file,
        license=sha(license_text),
        snippet=snippet(before.decode(), symbol),
    )


def materialize(task, pins, fixed=False):
    repo = TASKS[task][0]
    p = pins[task]
    package = SITES[repo][1]
    root = WORK / ("fixed" if fixed else "base") / task
    root.mkdir(parents=True, exist_ok=True)
    revision = p["fix"] if fixed else p["parent"]
    names = git(repo, "ls-tree", "-r", "--name-only", revision, "--", package).decode().splitlines()
    for path in names:
        if not path.endswith(".py") or "/tests/" in path:
            continue
        target = root / path.removeprefix("src/")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git(repo, "show", revision + ":" + path))
    if repo == "humanize":
        (root / "humanize/_version.py").write_text('__version__ = "0+fixture"\n')
    (root / "test_public.py").write_bytes(git(repo, "show", p["fix"] + ":" + p["test"]))
    target = root / p["source"].removeprefix("src/")
    if (
        sha(target.read_bytes()) != p["after" if fixed else "before"]
        or sha((root / "test_public.py").read_bytes()) != p["tests"]
    ):
        raise ValueError("fixture drift")
    return root


def prepare():
    (WORK / "repos").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(fetch, SITES))
        pins = dict(zip(TASKS, pool.map(pin, TASKS), strict=True))
        if (OUT / "pins.json").is_file():
            if read("pins") != pins:
                raise ValueError("changed pins")
        else:
            (OUT / "pins.json").write_text(json.dumps(pins, indent=2) + "\n")
        for repo in SITES:
            for k, p in pins.items():
                if TASKS[k][0] != repo:
                    continue
                data = git(repo, "show", p["parent"] + ":" + p["license_file"])
                target = OUT / "licenses" / (repo + ".txt")
                target.parent.mkdir(exist_ok=True)
                clean = (
                    "\n".join(line.rstrip() for line in data.decode().splitlines()).strip() + "\n"
                )
                if target.exists() and target.read_text() != clean:
                    raise ValueError("license drift")
                if not target.exists():
                    target.write_text(clean)
        for fixed in (False, True):
            list(pool.map(lambda key, fixed=fixed: materialize(key, pins, fixed), TASKS))
    print(len(pins), "verified historical pairs")


if __name__ == "__main__":
    prepare()
