"""One conditional retry at most, with a new thread and a different view."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter
from urllib.request import urlopen

from glyphwire._json import dump, load

from ..evidence.client import connected
from ..upstream.prepare import sha, snippet
from .cases import TASKS, WORK, read
from .checks import check
from .guest import Engine, validate
from .protocol import DEV, PINS, SYSTEM, VIEWS, binding, question, schedule, score_cases


def public(key):
    p = PINS[key]
    url = "https://raw.githubusercontent.com/" + p["slug"] + "/" + p["parent"] + "/" + p["source"]
    with urlopen(url, timeout=35) as resp:
        data = resp.read(1500000)
    if (
        sha(data) != p["base"][p["source"].removeprefix("src/")]
        or snippet(data.decode(), TASKS[key]["symbol"]) != p["snippet"]
    ):
        raise ValueError("public source drift")
    validate(WORK / "base" / key, p["base"])
    return key


def disabled(*args):
    raise RuntimeError("tools disabled")


def same(old, plan, kind, reference):
    key = plan["task"]
    if (
        not plan.items() <= old.items()
        or old["view"] != kind
        or old["prompt"] != binding(key, kind, reference)
        or old["failed"] != score_cases(key, old["observed"])
    ):
        raise ValueError("resume mismatch")


def run(client, engine, path):
    refs = read("preflight")
    done = list(map(load, path.read_text().splitlines())) if path.exists() else []
    index = 0
    with path.open("a") as log:
        for job, plan in enumerate(schedule(), 1):
            key = plan["task"]
            for n, kind in enumerate((plan["first"], VIEWS[1 - VIEWS.index(plan["first"])]), 1):
                meta = plan | dict(job=job, attempt=n)
                if index < len(done):
                    row = done[index]
                    same(row, meta, kind, refs[key])
                else:
                    start = perf_counter()
                    q = question(key, kind, refs[key])
                    answer = client.session(
                        plan["model"], q, [], SYSTEM, DEV, disabled, max_calls=0
                    )
                    generated = perf_counter()
                    grade = check(engine, key, answer["reply"])
                    end = perf_counter()
                    row = dict(
                        **meta,
                        view=kind,
                        prompt=binding(key, kind, refs[key]),
                        **answer,
                        **grade,
                        generation=round(generated - start, 6),
                        gate=round(end - generated, 6),
                        elapsed=round(end - start, 6),
                    )
                    print(dump(row), file=log, flush=True)
                    print(
                        job,
                        n,
                        key,
                        kind,
                        plan["model"],
                        row["check"],
                        row["failed"],
                        row["elapsed"],
                        flush=True,
                    )
                index += 1
                if not row["failed"]:
                    break
    if index < len(done):
        raise ValueError("extra rows")


def main(path):
    with ThreadPoolExecutor(max_workers=3) as pool:
        print("Verified", list(pool.map(public, TASKS)), flush=True)
    engine = Engine()
    with connected() as client:
        run(client, engine, path)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
