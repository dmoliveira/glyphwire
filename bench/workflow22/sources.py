"""Compare public files byte for byte at their fixed revisions without executing code."""

import subprocess

from ..checked_edits.trial import require
from .cases import PROJECTS, read
from .upstream import FILES


def verify():
    pins = read("pins")
    tests = read("upstream-tests")
    for k, (repo, path, lic) in PROJECTS.items():
        p = pins[k]
        require((repo, path) == (p["repo"], p["path"]) and lic in p["files"], "upstream metadata")
        files = p["files"] | {FILES[k][0]: tests[k]}
        for name, body in files.items():
            url = f"https://raw.githubusercontent.com/{repo}/{p['rev']}/{name}"
            raw = subprocess.check_output(
                [
                    "curl",
                    "--fail",
                    "--silent",
                    "--show-error",
                    "--max-time",
                    "45",
                    "--retry",
                    "2",
                    url,
                ]
            )
            require(raw == body.encode(), f"file mismatch {name}")
        print(repo, len(files), "pinned files verified", flush=True)


if __name__ == "__main__":
    verify()
