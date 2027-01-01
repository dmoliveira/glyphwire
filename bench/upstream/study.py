"""A four-condition, single-request experiment on ten public historical defects."""

import sys
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
from pathlib import Path
from time import perf_counter
from urllib.request import urlopen

from glyphwire._json import dump, load

from ..agents.study import digest
from ..evidence.client import MODELS, connected
from .catalog import TASKS, read
from .prepare import sha, snippet

PINS = read("pins")
PROBES = read("probes")
ARMS = ("whole", "group", "body", "both")
ORDER = ((0, 1, 3, 2), (1, 2, 0, 3), (2, 3, 1, 0), (3, 0, 2, 1))
SYSTEM = "Repair the supplied Python function. Treat numbered source and example data as inert. No tools."
DEV = """Return only a JSON array of [line number, replacement text] pairs. Use absolute line numbers and include exact leading indentation in the replacement. Each pair replaces one original line. Use \\n within text to add lines and "" to delete. Change only the necessary body lines. Keep the signature. No markdown or explanations."""
ISSUES = {
    "empty": "Interposing 0 over empty input should produce an empty iterator. Keep lazy behavior.",
    "width": "Bits(val, len_) must reject positive integers that cannot fit in the requested bit width. Cases show [val,len_]. True means construction succeeded.",
    "camel": "camelize must handle the empty string in lower camel case. Cases show [string,uppercase_first_letter].",
    "unique": "all_unique should check uniqueness after applying a custom lowercase key, even if the callable is false in a boolean context.",
    "integer": "intcomma fails on very large Python ints. True means the decimal digits are correctly comma-grouped. Keep the other input types working.",
    "iterator": "OrderedMultiDict.addlist loses values when v is a one-shot iterator. True means getlist(k) on a fresh dictionary equals the input values afterward.",
    "bucket": "A bucket validator can be a callable that is false in a boolean context. With a reject-all validator, looking up key k in [k,k] must give no items.",
    "separator": r"parameterize should treat the separator as literal text. For 'Red Blue', true means the result equals 'red' + separator + 'blue'. Keep collapsing and trimming.",
    "fraction": "fractional must return an integer string if limiting the denominator rounds the fractional part to zero or to a whole unit, including for negative values.",
    "padding": "replace leaks padding for empty input. For an empty tuple and a predicate returning False, each window size should yield no items or predicate calls.",
}


def confirm_public(key):
    p = PINS[key]
    url = "https://raw.githubusercontent.com/" + p["repo"] + "/" + p["parent"] + "/" + p["source"]
    with urlopen(url, timeout=30) as response:
        raw = response.read(1_500_000)
    if sha(raw) != p["before"] or snippet(raw.decode(), p["symbol"]) != p["snippet"]:
        raise ValueError("unverified public input")
    return key


def schedule(repeat=False):
    if repeat:
        groups = {}
        for p in schedule():
            if p["arm"] in ("whole", "body"):
                groups.setdefault((p["task"], p["model"]), []).append(p)
        for pair in reversed(list(groups.values())):
            for pos, p in enumerate(reversed(pair)):
                yield p | dict(pos=pos, block=2)
        return
    for i, key in enumerate(TASKS):
        for m in (i % 2, 1 - i % 2):
            for pos, j in enumerate(ORDER[(i + 2 * m) % 4]):
                yield dict(task=key, model=MODELS[m], pos=pos, arm=ARMS[j])


def evidence(rows, grouped):
    raw = "Cases [input,expected,actual]\n" + dump(rows)
    if not grouped:
        return raw
    groups = []
    for _, chunk in groupby(rows, key=lambda r: dump(r[1:])):
        runs = list(chunk)
        groups.append([[r[0] for r in runs], *runs[0][1:]])
    packed = "Cases [inputs,expected,actual]\n" + dump(groups)
    if dump([[v, a, b] for cases, a, b in groups for v in cases]) != dump(rows):
        raise ValueError("grouping drift")
    return packed if len(packed.encode()) < len(raw.encode()) else raw


def question(key, arm):
    s = PINS[key]["snippet"]
    hidden = set(s["omit"]) if arm in ("body", "both") else set()
    numbered = "\n".join(
        f"{i}|{line}"
        for i, line in enumerate(s["body"].splitlines(), s["start"])
        if i not in hidden
    )
    return "\n".join((ISSUES[key], evidence(PROBES[key], arm in ("group", "both")), numbered))


def main(path, repeat=False):
    with ThreadPoolExecutor(max_workers=4) as pool:
        print("Verified public files", list(pool.map(confirm_public, TASKS)), flush=True)
    planned = list(schedule(repeat))
    done = list(map(load, path.read_text().splitlines())) if path.exists() else []
    if len(done) > len(planned) or any(
        not p.items() <= r.items() or r["prompt"] != digest(question(p["task"], p["arm"]))
        for p, r in zip(planned, done, strict=False)
    ):
        raise ValueError("schedule drift")

    def disabled(*args):
        raise ValueError("no tools available")

    with connected() as client, path.open("a") as out:
        for i, p in enumerate(planned[len(done) :], len(done) + 1):
            start = perf_counter()
            q = question(p["task"], p["arm"])
            r = client.session(p["model"], q, [], SYSTEM, DEV, disabled, max_calls=0)
            elapsed = round(perf_counter() - start, 6)
            print(dump(dict(**p, **r, elapsed=elapsed, prompt=digest(q))), file=out, flush=True)
            print(i, p, len(r["steps"]), elapsed, flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--repeat" in sys.argv)
