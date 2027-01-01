"""Prompt contrast on six selected issues. Run new tests only after collecting the schedule."""

import sys
from itertools import permutations, product
from pathlib import Path

from glyphwire._json import dump

from ..evidence.client import MODELS, connected
from ..upstream.patches import identity
from .guest import Engine
from .protocol import PINS, decode, message, parse, show
from .trial import disabled, records, references, require

HINTS = {
    "tag": (9, "Use fat3 in every architecture that previously emitted fat32."),
    "plural": (9, "Apply the same rule to numeric strings with an explicit plural."),
    "hour": (17, "Reject a trailing colon with no seconds, too."),
    "boolean": (8, "Disabling errors must still map NONE to False by default."),
    "argument": (21, "The deprecation suffix ! belongs outside any existing brackets."),
    "integer": (10, "Negative infinity strings also return the caller's default."),
}
STYLES = ("original", "example", "rule")
ORDER = tuple(permutations(STYLES))
ISSUES = ("tag", "hour", "argument")


def probes():
    checks = {
        "tag": product(((10, 1), (10, 4), (10, 8), (12, 2)), ("x86_64", "i386", "ppc", "arm64")),
        "plural": (
            (n, "child", pl)
            for n, pl in product(
                ("1.00", "1.0001", "1.9", 1.75, 2.5, -1.7, 0.4, 1), ("children", None)
            )
        ),
        "hour": (
            (val.encode("ascii"),)
            for val in (
                "11:31:",
                "18:55:",
                "00:00:",
                "08:31:Z",
                "01:23:+01",
                "11:3104",
                "11:3104Z",
                "02:0612.555",
                "05:27",
                "04:06Z",
                "16:54:17",
                "16:54:17.78",
                "23:59:59,4",
                "095701",
                "18:04+02:00",
                "08:41:30-04:00",
            )
        ),
        "boolean": product(("nOnE", "NoNE", "OFF", "none "), (True, False), (True, False)),
        "argument": product(("[RED]", "[x|y]", "red", "[partial"), (False,), (1, 3), (True, False)),
        "integer": (
            (x, -37)
            for x in (
                "-infinity",
                "Infinity",
                "+inf",
                "-INF",
                "1e350",
                "-5e700",
                "1E309",
                "2.5e400",
                "3.75",
                "-5e0",
                "NaN",
                "0.001",
                "-0",
                None,
                "8271",
                "d",
            )
        ),
    }
    return {k: ["f" + repr(v) for v in seq] for k, seq in checks.items()}


def schedule(refs):
    for i, (k, (j, note)) in enumerate(HINTS.items()):
        ref = refs[k]
        require(j >= 7 and j in ref["changes"], "missing contrast")
        prompt = message(k, "trim", ref)
        second = f"Also {ref['cases'][j]} expected {show(ref['fixed'][j])}."
        for m in (i % 2, 1 - i % 2):
            for z in ORDER[(i + 3 * m) % len(ORDER)]:
                suffix = {"original": "", "example": "\n" + second, "rule": "\n" + note}[z]
                parts = (*prompt[:2], prompt[2] + suffix)
                meta = dict(key=k, model=MODELS[m], style=z, prompt=identity(dump(parts)))
                yield meta, parts


def validate_probes(refs):
    for k, q in probes().items():
        require(
            len(q) == len(set(q)) == 16 and not set(q).intersection(refs[k]["cases"]),
            "not new: " + k,
        )


def collect(root):
    refs = references()
    validate_probes(refs)
    target = root / "contrast.jsonl"
    existing = records(target) if target.exists() else []
    require(len(existing) <= 36, "extra calls")
    with connected() as client, target.open("a") as stream:
        for i, (meta, (system, dev, prompt)) in enumerate(schedule(refs)):
            if i < len(existing):
                require(meta.items() <= existing[i].items(), "different prompt")
                continue
            r = meta | client.session(meta["model"], prompt, [], system, dev, disabled, max_calls=0)
            print(dump(r), file=stream, flush=True)
            print(i + 1, meta["key"], meta["style"], r["steps"], r["output"], flush=True)


def grade(root):
    refs = references()
    validate_probes(refs)
    jobs = list(zip(schedule(refs), records(root / "contrast.jsonl"), strict=True))
    engine = Engine()
    new = probes()
    data = {}
    for k, q in new.items():
        data[k] = dict(
            cases=q,
            **{side: engine.run(k, PINS[k][side]["body"], q) for side in ("before", "after")},
        )
        require(data[k]["before"] != data[k]["after"], "unchanged probes")
        print("reference", k, flush=True)
    grades = []
    for (meta, _), r in jobs:
        require(meta.items() <= r.items(), "call order")
        k = r["key"]
        obs = None
        state = parse(k, "trim", r["reply"])
        if state["patch"]:
            body = decode(k, "trim", r["reply"])[0]
            obs = engine.run(k, body, new[k] + refs[k]["cases"])
        grades.append(dict(record=identity(dump(r)), **state, observed=obs))
        print(k, r["style"], state["status"], flush=True)
    for name, rows in (("contrast-grades", grades), ("contrast-reference", [data])):
        dest = root / (name + ".jsonl")
        text = "".join(dump(row) + "\n" for row in rows)
        if dest.exists():
            require(dest.read_text() == text, "grade drift")
        else:
            dest.write_text(text)


if __name__ == "__main__":
    {"live": collect, "grade": grade}[sys.argv[1]](Path(sys.argv[2]))
