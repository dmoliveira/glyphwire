"""Inspect one recorded input, proposed edit and independent verdict without executing it."""

import argparse
import difflib

from glyphwire._json import dump, load

from .catalog import OUT, TASKS, read
from .patches import apply
from .report import score
from .study import ARMS, MODELS, PINS, question, schedule


def records(repeat=False):
    trials, grades, allow, extra = (
        ("repeat", "repeat-grades", "repeat-reviewed", "repeat-extra")
        if repeat
        else ("trials", "grades", "reviewed", "extra")
    )
    approved = set(read(allow))
    aux = read(extra)
    examples = read("visible")

    def lines(name):
        return (OUT / (name + ".jsonl")).read_text().splitlines()

    for p, r, g in zip(schedule(repeat), lines(trials), lines(grades), strict=True):
        data, grade = load(r), load(g)
        row = score(p, data, grade, approved)
        key = p["task"]
        source = PINS[key]["snippet"]
        candidate = apply(key, data["reply"])
        diff = list(
            difflib.unified_diff(
                source["body"].splitlines(), candidate.splitlines(), lineterm="", n=1
            )
        )[2:]
        differences = []
        for change in aux[key]["variants"][row["patch"]]:
            case, expected = aux[key]["reference"][change["index"]]
            differences.append(dict(case=case, expected=expected, actual=change["actual"]))
        yield dict(
            row=row,
            prompt=question(key, p["arm"]),
            reply=data["reply"],
            diff="\n".join(diff),
            failed=grade["failed"],
            differences=differences,
            additional=len(aux[key]["reference"]),
            examples=examples[row["patch"]],
        )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--task", choices=list(TASKS), default="padding")
    ap.add_argument("--model", choices=MODELS, default=next(m for m in MODELS if "terra" in m))
    ap.add_argument("--arm", choices=ARMS)
    ap.add_argument("--repeat", action="store_true")
    args = ap.parse_args()
    arm = args.arm or ("body" if args.repeat else "both")
    if args.repeat and arm not in ("whole", "body"):
        ap.error("Only whole and body were repeated")
    for item in records(args.repeat):
        r = item["row"]
        if (r["model"], r["arm"], r["task"]) != (args.model, arm, args.task):
            continue
        print("GLYPHWIRE 19   /  ", args.model, arm, "(recorded)")
        print("\nINPUT\n", item["prompt"], sep="")
        print("\nPROPOSED DIFF  /  function-relative lines\n", item["diff"], sep="")
        print(
            f"\n{r['input']} input + {r['output']} output tokens  /  {r['generation']:.2f}s generation"
        )
        print(f"Prompt examples replayed  {len(item['examples'])}")
        print(
            f"Upstream tests passed  {r['assertions'] - len(item['failed'])}/{r['assertions']}",
            *item["failed"],
        )
        print(
            f"Additional cases matching reference  {item['additional'] - len(item['differences'])}/{item['additional']}"
        )
        if item["differences"]:
            print("First difference ", dump(item["differences"][0]))
        return
    raise ValueError("missing record")


if __name__ == "__main__":
    main()
