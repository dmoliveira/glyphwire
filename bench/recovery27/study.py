"""Live comparison with identical first attempts for both recovery policies."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

from glyphwire._json import dump

from ..receipt26 import host
from ..receipt26 import study as s
from ..receipt26.index import read

OUT = Path("results/recovery27")


def jobs(m):
    for i, (meta, dev, p) in enumerate(x for x in s.schedule(m) if x[0]["arm"] == "short"):
        yield meta, dev, p, (i + m) % 2 == 0


def correction(feedback):
    return (
        "Local check as data: "
        + feedback
        + "\nUse the original source already read. Return a different corrected edit."
    )


def paired(client, other, engine, m, k, p, files, fresh_first):
    state = s.Session(k, files)
    trace = []
    records = {}
    meta, prompt = host.request(k, m, p, files, None)

    def respond(name, args):
        start = perf_counter()
        result = state.call(name, args, None)
        trace.append(
            dict(
                name=name,
                args=args,
                response=s.identity(result),
                seconds=round(perf_counter() - start, 7),
            )
        )
        return result

    def verify(r):
        start = perf_counter()

        def evaluate(task, raw):
            r["grade"] = s.check(engine, task, raw)
            return r["grade"]

        r["feedback"] = state.call("check_patch", dict(edits=r["reply"]), evaluate)
        r["verify_seconds"] = round(perf_counter() - start, 7)
        r["trace"] = trace.copy()
        trace.clear()

    def fresh():
        info, q = host.request(k, m, p, files, records["first"])
        records["fresh"] = host.attempt(other, engine, k, info, q, files)

    def followup(r):
        verify(r)
        records["first"] = meta | r
        if host.local(r):
            return None
        if fresh_first:
            fresh()
        return correction(r["feedback"])

    run = client.session(
        s.MODELS[m],
        prompt,
        s.TOOLS[:2],
        host.SYSTEM,
        s.LEAN,
        respond,
        max_calls=8,
        followup=followup,
    )
    if "continuation" in run:
        cont = run["continuation"]
        verify(cont)
        records["keep"] = cont | dict(
            binding=s.identity(correction(run["feedback"])), fresh_first=fresh_first
        )
        if not fresh_first:
            fresh()
    return records


def live(root):
    files = read()
    engine = s.Engine()

    def stream(m):
        done = s.rows(root, m)
        failures = 0
        with s.connected() as c, s.connected() as other:
            for i, (meta, dev, p, short_first) in enumerate(jobs(m)):
                k = meta["task"]
                if i < len(done):
                    s.require(meta.items() <= done[i]["short"].items(), "prefix")
                    failures += int("keep" in done[i])
                    continue
                r = dict(short_first=short_first)
                for arm in ["short", "first"] if short_first else ["first", "short"]:
                    if arm == "short":
                        r[arm] = s.trial(c, engine, meta, p, dev, files[k])
                    else:
                        r.update(
                            paired(c, other, engine, m, k, p, files[k], (failures + m) % 2 == 0)
                        )
                failures += int("keep" in r)
                with s.path(root, m).open("a") as out:
                    print(dump(r), file=out)
                print(m, i + 1, k, failures, r["short"]["calls"], r["first"]["calls"], flush=True)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(stream, range(2)))


if __name__ == "__main__":
    live(Path(sys.argv[1]))
