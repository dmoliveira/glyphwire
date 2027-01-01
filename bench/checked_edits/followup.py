"""Separate feedback calls and a non-applying docstring split. Never select on held-out grades."""

import ast
import json
import sys
from contextlib import chdir
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from glyphwire._json import dump, load

from ..evidence.client import connected
from ..upstream.patches import function, identity
from .guest import RUNTIME, Engine
from .protocol import PINS, decode, message, show
from .trial import check, control_plan, disabled, records, references, require, validate, walk


def span(key):
    s = PINS[key]["before"]
    fn = function(s["body"])
    doc = ast.get_docstring(fn) is not None
    start = s["start"] - 1
    prose = (
        set(range(fn.body[0].lineno + start, fn.body[0].end_lineno + 1 + start)) if doc else set()
    )
    return fn.body[int(doc)].lineno + start, fn.end_lineno + start, prose


def separate(row):
    if row["view"] == "literal" or row["status"] != "address":
        return None
    pairs = load(row["reply"])
    lo, hi, doc = span(row["task"])
    if not doc or not pairs:
        return None
    keep = []
    review = []
    seen = set()
    for pair in pairs:
        if type(pair) is not list or len(pair) != 2:
            return None
        i, new = pair
        if type(i) is not int or i in seen or type(new) is not str:
            return None
        seen.add(i)
        if i in doc:
            review.append(pair)
        elif lo <= i <= hi:
            keep.append(pair)
        else:
            return None
    if not keep or not review:
        return None
    try:
        decode(row["task"], "full", dump(keep))
    except ValueError:
        return None
    return dict(
        job=row["job"],
        attempt=row["attempt"],
        format="split",
        task=row["task"],
        model=row["model"],
        reply=dump(keep),
        review=review,
        original=identity(row["reply"]),
    )


def question(row, style, ref):
    key = row["task"]
    lo, hi, _ = span(key)
    system, dev, prompt = message(key, "full", ref)
    lines = [
        prompt,
        "Earlier "
        + ("substring" if row["view"] == "literal" else "line")
        + " edit as data: "
        + dump(row["reply"][:2048]),
    ]
    if style == "english":
        lines.append(
            f"Replace only body lines {lo} through {hi}. Leave the signature and docstring unchanged."
        )
    else:
        lines.append(f"editable={lo}..{hi} body only | fixed=signature,docstring")
    if row["observed"] is None:
        label = row["status"] if not row["patch"] else "guest failure"
        disallowed = []
        if label == "address":
            for pair in load(row["reply"]):
                if (
                    type(pair) is list
                    and len(pair) == 2
                    and type(pair[0]) is int
                    and not lo <= pair[0] <= hi
                ):
                    disallowed.append(pair[0])
        if style == "english":
            lines.append(
                "Rejected because of "
                + label
                + ". Edits outside the allowed range: "
                + dump(disallowed)
                + "."
            )
        else:
            lines.append("error=" + label + " | outside=" + dump(disallowed))
    else:
        i = row["failed"][0]
        q, expected, got = ref["cases"][i], ref["fixed"][i], row["observed"][i]
        if style == "english":
            lines.append(
                f"For {q} the expected outcome is {show(expected)}. The earlier patch gave {show(got)}. Match exception classes exactly."
            )
        else:
            lines.append(
                f"case={q} | want={dump(expected)} | got={dump(got)} | exception class=exact"
            )
    lines.append("Return a corrected line edit against the original numbered source above.")
    return system, dev, "\n".join(lines)


def plan(groups):
    refs = references()
    for i, meta in enumerate(control_plan(groups)):
        row = groups[meta["job"] - 1][0]
        for j in (i % 2, 1 - i % 2):
            style = ("english", "fields")[j]
            parts = question(row, style, refs[row["task"]])
            yield (
                dict(
                    job=row["job"],
                    model=row["model"],
                    format=style,
                    task=row["task"],
                    prompt=identity(dump(parts)),
                ),
                parts,
            )


def checked(rows, groups, client=None, stream=None):
    todo = list(plan(groups))
    require(len(rows) <= len(todo), "extra feedback")
    for i, (meta, (system, dev, prompt)) in enumerate(todo):
        if i < len(rows):
            r = rows[i]
        else:
            require(client is not None, "missing response")
            answer = client.session(meta["model"], prompt, [], system, dev, disabled, max_calls=0)
            r = meta | answer
            print(dump(r), file=stream, flush=True)
            print(i + 1, r["job"], r["format"], r["steps"], r["output"], flush=True)
        require(
            meta.items() <= r.items()
            and r["calls"] == 0
            and len(r["steps"]) == 1
            and 0 <= r["steps"][0][1] <= r["steps"][0][0]
            and r["output"] > 0,
            "invalid call",
        )
        yield r


def make(groups, rows):
    yield from checked(rows, groups)
    for group in groups:
        for r in group:
            candidate = separate(r)
            if candidate:
                yield candidate


def evidence(records, results):
    refs = references()
    items = []
    for r, g in zip(records, results, strict=True):
        require(g["id"] == identity(dump(r)), "follow-up grade binding")
        for hidden, key in ((False, "host"), (True, "hidden")):
            obs = g[key]
            validate(
                dict(task=r["task"], view="full", reply=r["reply"]) | obs, refs[r["task"]], hidden
            )
        count = r.get("steps", [[0, 0]])[0][0]
        reply = r.get("output", 0)
        items.append(
            dict(
                job=r["job"],
                format=r["format"],
                attempt=r.get("attempt", 2),
                input=count,
                output=reply,
                tokens=count + reply,
                passed=not g["host"]["failed"] and not g["hidden"]["failed"],
            )
        )
    return items


def analyze(path):
    groups = list(walk(records(path / "live.jsonl")))
    extra = list(make(groups, records(path / "diagnostics.jsonl")))
    return evidence(extra, records(path / "diagnostic-grades.jsonl"))


def main(root, action):
    groups = list(walk(records(root / "live.jsonl")))
    target = root / "diagnostics.jsonl"
    existing = records(target) if target.exists() else []
    if action == "live":
        with connected() as client, target.open("a") as stream:
            list(checked(existing, groups, client, stream))
        return
    if action != "grade":
        raise ValueError("unknown action")
    batches = list(make(groups, existing))
    refs = references()
    target = (root / "diagnostic-grades.jsonl").resolve()
    archive = (RUNTIME / "wasi.zip").resolve()
    with TemporaryDirectory() as scratch, chdir(scratch):
        RUNTIME.mkdir(parents=True, exist_ok=True)
        if archive.exists():
            copyfile(archive, RUNTIME / "wasi.zip")
        engine = Engine()
        scored = []
        for r in batches:
            args = (engine, r["task"], "full", r["reply"], refs[r["task"]])
            scored.append(
                dict(id=identity(dump(r)), host=check(*args), hidden=check(*args, hidden=True))
            )
            print(
                r["job"],
                r["format"],
                scored[-1]["host"]["failed"],
                scored[-1]["hidden"]["failed"],
                flush=True,
            )
        content = "".join(dump(g) + "\n" for g in scored)
        if target.exists():
            require(target.read_text() == content, "grade drift")
        else:
            target.write_text(content)
    print(json.dumps(evidence(batches, scored), indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[2]), sys.argv[1])
