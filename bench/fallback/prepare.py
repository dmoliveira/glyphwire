"""Pin Git trees, preserve public source notices and stage read-only WASI fixtures."""

import json
import subprocess
import urllib.request
from zipfile import ZipFile

from ..upstream.prepare import sha, snippet
from .cases import OUT, SITES, TASKS, WORK, read

URL = "https://github.com/brettcannon/cpython-wasi-build/releases/download/v3.13.15/python-3.13.15-wasi_sdk-24.zip"
CHECKSUM = "67e1c32a85d5e0600c0939f5fd4023ca0127f1a9e81f5499697467bda67af78d"


def install():
    archive = WORK / "wasi.zip"
    if not archive.exists():
        urllib.request.urlretrieve(URL, archive)
    if sha(archive.read_bytes()) != CHECKSUM:
        raise ValueError("unexpected interpreter archive")
    with ZipFile(archive) as z:
        z.extractall(WORK / "wasm")


def prepare(key, previous):
    t = TASKS[key]
    slug, pkg, license_file = SITES[t["repo"]]
    repo = WORK / "repos" / slug.split("/")[-1]
    if not repo.exists():
        subprocess.run(
            ["git", "clone", "--bare", "-q", "https://github.com/" + slug + ".git", repo],
            check=True,
        )

    def git(*a):
        return subprocess.check_output(["git", "-C", repo, *a])

    fix = git("rev-parse", previous.get(key, t)["fix"]).decode().strip()
    if not fix.startswith(t["fix"]):
        raise ValueError("unexpected revision")
    parent = git("rev-parse", fix + "^").decode().strip()
    source = pkg + "/" + t["file"]
    p = dict(
        slug=slug,
        parent=parent,
        fix=fix,
        source=source,
        test=t["tests"],
        test_hash=sha(git("show", fix + ":" + t["tests"])),
    )
    license_bytes = git("show", parent + ":" + license_file)
    p["license"] = sha(license_bytes)
    license_path = OUT / "licenses" / (slug.split("/")[-1] + ".txt")
    clean = "\n".join(x.rstrip() for x in license_bytes.decode().splitlines()).strip() + "\n"
    if license_path.exists() and license_path.read_text() != clean:
        raise ValueError("different notices")
    license_path.write_text(clean)
    for label, rev in (("base", parent), ("fixed", fix)):
        root = WORK / label / key
        files = {}
        for name in git("ls-tree", "-r", "--name-only", rev, "--", pkg).decode().splitlines():
            if not name.endswith(".py") or "/tests/" in name:
                continue
            rel = name.removeprefix("src/")
            target = root / rel
            code = git("show", rev + ":" + name)
            files[rel] = sha(code)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(code)
            if name == source and label == "base":
                p["snippet"] = snippet(code.decode(), t["symbol"])
        p[label] = files
    if previous and previous[key] != p:
        raise ValueError("fixture drift")
    return p


def main():
    (WORK / "repos").mkdir(parents=True, exist_ok=True)
    (OUT / "licenses").mkdir(parents=True, exist_ok=True)
    install()
    pins = {}
    previous = read("pins") if (OUT / "pins.json").exists() else {}
    for key in TASKS:
        pins[key] = prepare(key, previous)
        print(key, len(pins[key]["snippet"]["body"].splitlines()), flush=True)
    (OUT / "pins.json").write_text(json.dumps(pins, indent=2) + "\n")


if __name__ == "__main__":
    main()
