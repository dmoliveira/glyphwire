"""Transfer a scoped Git evidence selector to a second project."""

import argparse
import subprocess
from itertools import permutations
from pathlib import Path
from random import Random

from bench.evidence.client import MODELS, connected
from bench.evidence.study import PROMPT, evidence, expected
from bench.windows.codec import WIDTH, paths
from bench.windows.study import collect, digest
from bench.windows.transfer import EXTRA, OTHER
from glyphwire._json import dump

ARCHIVE = "2320a9e0e148e44a4063a53b6ed0946f8f45112b49a930571ad0290c5cab6e02"
ARMS = ("filtered", "bits", "adaptive")
OUT = Path("results/adaptive")


def packet(case, arm):
    names, review, activity = case
    if (
        not isinstance(names, list)
        or len(names) != 6
        or len(set(names)) != 6
        or any(not isinstance(p, str) or not p for p in names)
    ):
        raise ValueError("six different paths required")
    for table in (review, activity):
        if type(table) is not list or len(table) != WIDTH:
            raise ValueError("missing steps")
        for row in table:
            paths(row)
    if arm != "adaptive":
        if arm not in ARMS:
            raise ValueError("unknown format")
        return arm, evidence(case, arm)
    filtered = evidence(case, "filtered")
    touches = [[i for i, row in enumerate(activity, 1) if name in row] for name in names]
    first = [next((i for i, row in enumerate(review, 1) if name in row), 0) for name in names]
    if first == [hits[0] if hits else 0 for hits in touches]:
        tag = "touches"
        compact = dump(
            {
                "format": "Touch steps per path in request order. First difference equals first touch or 0.",
                "touches": touches,
            }
        )
    else:
        tag = "separate"
        compact = dump(
            {
                "format": "Both arrays in request order. First difference is independent of touch steps.",
                "first_difference": first,
                "touches": touches,
            }
        )
    if len(compact.encode()) >= len(filtered.encode()):
        return "filtered", filtered
    return tag, compact


def revisions(w):
    end = (EXTRA - w - 1) * WIDTH
    return [OTHER + f"~{n}" for n in range(end + WIDTH, end - 1, -1)]


def git(repo, *args):
    return (
        subprocess.check_output(["git", "--no-replace-objects", *args], cwd=repo)
        .decode()
        .rstrip("\0")
        .split("\0")
    )


def select(w, review, activity):
    rng = Random(50291 + w)
    touched = set().union(*activity)
    all_paths = touched.union(*review)
    pool = sorted(all_paths)
    rng.shuffle(pool)
    prior = [p for p in pool if p not in touched]
    repeated = [p for p in pool if sum(p in row for row in activity) > 1]
    singles = [p for p in pool if p in touched and p not in repeated]
    chosen = (prior[:1] + repeated[:3] + singles + repeated[3:] + prior[1:])[:5]
    absent = chosen[0] + "s"
    if len(chosen) != 5 or absent in all_paths:
        raise ValueError("unexpected sample")
    chosen.append(absent)
    rng.shuffle(chosen)
    return chosen, review, activity


def fixtures(repo):
    source = collect(repo, OTHER, EXTRA)
    if digest(source) != ARCHIVE:
        raise ValueError("different Git data")
    data = {}
    for w in range(EXTRA):
        review, activity = source[3 * w + 1 : 3 * w + 3]
        refs = revisions(w)
        base = refs[0] + ("~4" if w % 2 else "")
        if w % 2:
            review = [
                sorted(
                    filter(
                        None,
                        git(
                            repo,
                            "diff-tree",
                            "--no-commit-id",
                            "--no-renames",
                            "-r",
                            "--name-only",
                            "-z",
                            base,
                            rev,
                        ),
                    )
                )
                for rev in refs[1:]
            ]
        case = select(w, review, activity)

        def tree(ref):
            entries = git(repo, "ls-tree", "-r", "-z", ref)
            return {path: meta for meta, path in (line.split("\t", 1) for line in entries if line)}

        trees = [tree(rev) for rev in refs]
        origin = tree(base) if w % 2 else trees[0]
        for i, current in enumerate(trees[1:]):
            for rows, start in ((review, origin), (activity, trees[i])):
                changed = sorted(
                    p for p in current.keys() | start.keys() if current.get(p) != start.get(p)
                )
                if rows[i] != changed:
                    raise ValueError("incomplete or stale Git history")
        data[w] = case
    return data


def schedule():
    rng = Random(88711)
    windows = list(range(EXTRA))
    rng.shuffle(windows)
    orders = list(permutations(ARMS))[:3]
    orders += rng.sample(orders, 2)
    orders += [order[::-1] for order in orders]
    rng.shuffle(orders)
    for i, w in enumerate(windows):
        for model in MODELS if i % 2 == 0 else MODELS[::-1]:
            order = orders[i] if model == MODELS[0] else orders[i][::-1]
            for pos, arm in enumerate(order):
                yield dict(task_id=w, model=model, pos=pos, arm=arm)


def run(repo, path):
    data = fixtures(repo)
    print("fixture", digest(data), flush=True)
    for w, case in data.items():
        print(w, packet(case, "adaptive")[0], case[0], expected(case), flush=True)
    if path is None:
        return
    with path.open("x", buffering=1) as out, connected() as client:
        for i, t in enumerate(schedule(), 1):
            case = data[t["task_id"]]
            result = client.trial(
                t["model"], PROMPT + dump(case[0]), lambda c=case, a=t["arm"]: packet(c, a)[1]
            )
            out.write(dump(t | result) + "\n")
            print(i, t, result["seconds"], result["calls"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("--live", type=Path)
    args = parser.parse_args()
    run(args.repo, args.live)
