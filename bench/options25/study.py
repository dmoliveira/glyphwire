"""Paired, isolated trials of natural and symbolic option policies."""

import sys
from itertools import permutations
from pathlib import Path

from glyphwire._json import dump, load

from ..evidence.client import MODELS, connected
from ..upstream.patches import apply_to, identity
from ..upstream.study import DEV, SYSTEM
from .cases import TASKS, prompt, require, source

ARMS = ("brief", "prose", "compact")
ORDER = list(permutations(ARMS))


def jobs(m):
    for i, k in enumerate(TASKS):
        for arm in ORDER[(i + m * 3) % 6]:
            p = prompt(k, arm)
            yield (
                dict(task=k, model=MODELS[m], arm=arm, binding=identity(dump([SYSTEM, DEV, p]))),
                p,
            )


LEAN = r'Only JSON [[original line number,"exact replacement"],...]. Keep indentation. \n adds lines, "" deletes. Body only.'


def short_jobs(m):
    for i, k in enumerate(reversed(TASKS)):
        for j in range(2):
            arm = ("prose", "compact")[(i + j + m) % 2]
            p = prompt(k, arm)
            yield (
                dict(
                    task=k,
                    model=MODELS[m],
                    arm="short-" + arm,
                    binding=identity(dump([SYSTEM, LEAN, p])),
                ),
                p,
            )


def path(root, m):
    return root / f"model-{m}.jsonl"


def rows(root, m):
    file = path(root, m)
    return [load(x) for x in file.read_text().splitlines()] if file.exists() else []


def live(root, m, short=False):
    done = rows(root, m)
    with connected() as c:
        for i, (meta, p) in enumerate(short_jobs(m) if short else jobs(m)):
            if i < len(done):
                require(meta.items() <= done[i].items(), "prefix")
                continue
            r = c.session(meta["model"], p, [], SYSTEM, LEAN if short else DEV, None, max_calls=0)
            with path(root, m).open("a") as out:
                print(dump(meta | r), file=out)
            print(i + 1, m, meta["task"], meta["arm"], r["seconds"], flush=True)


def proposal(r):
    try:
        return "valid", apply_to(source(r["task"]), r["reply"])
    except ValueError as e:
        return str(e), None


if __name__ == "__main__":
    live(Path(sys.argv[1]), int(sys.argv[2]), "--short" in sys.argv)
