"""Two optional one-step renderings. IDs refer only to one display."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .study import (
    CASES,
    DEV,
    MODELS,
    SYSTEM,
    TASKS,
    candidates,
    connected,
    dump,
    identity,
    load,
    path,
    require,
    resolve,
    rows,
)

FORMATS = {
    "sparse": DEV["line"],
    "id": "Return only the JSON integer N from the requested isinstance_N call.",
}


def render(t, arm):
    lines = t["source"].splitlines()
    sites = candidates(t)
    if arm == "sparse":
        keep = {s["line"] for s in sites}
        return "\n".join(f"{n}|{v}" if n in keep else v for n, v in enumerate(lines, t["start"]))
    require(arm == "id" and "isinstance_" not in t["source"], "label collision")
    for index, site in reversed(list(enumerate(sites, 1))):
        i = site["line"] - t["start"]
        b = lines[i].encode()
        col = site["col"]
        require(b[col:].startswith(b"isinstance("), "unexpected call")
        lines[i] = (b[:col] + f"isinstance_{index}".encode() + b[col + 10 :]).decode()
    return "\n".join(lines)


def select(t, arm, raw):
    if arm == "sparse":
        return resolve(t, "line", raw)
    try:
        i = load(raw)
    except ValueError:
        return []
    ss = candidates(t)
    return [ss[i - 1]] if type(i) is int and 1 <= i <= len(ss) else []


def jobs(m):
    for i, k in enumerate(reversed(CASES)):
        t = TASKS[k]
        for arm in list(FORMATS)[:: 1 if (i + m) % 2 == 0 else -1]:
            p = "Trace " + t["hint"] + ".\n" + render(t, arm)
            yield (
                dict(
                    task=k,
                    model=MODELS[m],
                    arm=arm,
                    binding=identity(dump([SYSTEM, FORMATS[arm], p])),
                ),
                p,
            )


def live(root):
    def stream(m):
        done = rows(root, m)
        with connected() as c:
            for i, (meta, p) in enumerate(jobs(m)):
                if i < len(done):
                    require(meta.items() <= done[i].items(), "prefix")
                    continue
                r = c.session(meta["model"], p, [], SYSTEM, FORMATS[meta["arm"]], None, max_calls=0)
                with path(root, m).open("a") as f:
                    print(dump(meta | r), file=f)
                print(m, i + 1, meta["task"], meta["arm"], flush=True)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(stream, range(2)))


if __name__ == "__main__":
    live(Path(sys.argv[1]))
