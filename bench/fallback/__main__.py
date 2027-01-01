"""Inspect actual attempts and both grades without running generated code."""

import argparse
import difflib

from glyphwire._json import load

from ..upstream.patches import apply_to
from .cases import OUT, TASKS, read
from .protocol import PINS, question


def attempt(r, g, refs):
    key = r["task"]
    t = TASKS[key]
    s = PINS[key]["snippet"]
    changes = []
    if r["patch"]:
        source = apply_to(s, r["reply"])
        changes = list(
            difflib.unified_diff(s["body"].splitlines(), source.splitlines(), n=1, lineterm="")
        )[2:]
    stop = 1 + len(t["controls"])

    def failures(row, hidden=False):
        if row["observed"] is None:
            return []
        cases = t["hidden"] if hidden else [t["example"], *t["controls"]]
        return [
            dict(
                case=cases[i],
                expected=refs["fixed"][i + (stop if hidden else 0)],
                observed=row["observed"][i],
            )
            for i in row["failed"]
        ]

    return dict(
        job=r["job"],
        attempt=r["attempt"],
        task=key,
        model=r["model"],
        view=r["view"],
        status=r["status"],
        check=r["check"],
        hidden_check=g["check"],
        input=sum(v for v, c in r["steps"]),
        output=r["output"],
        local=failures(r),
        held=failures(g, True),
        local_pass=not r["failed"],
        hidden_pass=not g["failed"],
        local_n=stop,
        hidden_n=len(t["hidden"]),
        reply=r["reply"],
        diff="\n".join(changes),
        elapsed=r["elapsed"],
    )


def records():
    refs = read("preflight")

    def lines(name):
        return (OUT / (name + ".jsonl")).read_text().splitlines()

    for a, b in zip(lines("live"), lines("grades"), strict=True):
        r = load(a)
        yield attempt(r, load(b), refs[r["task"]])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--job", type=int, choices=range(1, 97), metavar="1..96", default=18)
    ap.add_argument("--prompt", action="store_true")
    args = ap.parse_args()
    for r in records():
        if r["job"] != args.job:
            continue
        print(
            f"JOB {args.job}  /  {r['task']}  /  {r['model']}  /  attempt {r['attempt']}  /  {r['view']}"
        )
        if args.prompt:
            print(question(r["task"], r["view"], read("preflight")[r["task"]]))
        print(r["diff"] or r["reply"])
        print(f"{r['input']}+{r['output']} tokens  /  {r['elapsed']:.2f}s")
        print(
            "Host", r["status"], r["check"], "pass" if r["local_pass"] else "fail", *r["local"][:1]
        )
        print("Held out", r["hidden_check"], "pass" if r["hidden_pass"] else "fail", *r["held"][:1])
        print()


if __name__ == "__main__":
    main()
