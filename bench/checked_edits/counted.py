"""Four-function pilot of an explicitly counted all-occurrences operation."""

import ast
import json
import sys
from contextlib import chdir
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from glyphwire._json import dump, load

from ..evidence.client import MODELS, connected
from ..upstream.patches import apply_to, function, identity
from ..upstream.prepare import snippet
from .guest import RUNTIME, Engine
from .protocol import LITERAL, PINS, SYSTEM, bounds, decode, literal, message
from .trial import disabled, records, references, require

RULE = r"""Return only a JSON array of [old text,new text] pairs for unique exact substrings of the original executable body. Alternatively, to change ALL identical attribute reads or ALL identical quoted strings, return just [[old text,new text,exact integer count]]. No overlaps. Use \n for newlines with exact indentation. Keep the signature. No markdown or explanations."""
BRANCHES = {
    "format": (
        """def display(label, verbose):
    if verbose:
        return label.lower() + "!"
    return label.lower()
""",
        "Only the verbose label needs uppercase. Keep ordinary labels lowercase.",
        [
            ("Blue", True),
            ("Blue", False),
            ("GO", False),
            ("ok", True),
            ("", True),
            ("aa", False),
            ("Md", True),
            ("Go", False),
        ],
        ["BLUE!", "blue", "go", "OK!", "!", "aa", "MD!", "go"],
    ),
    "status": (
        """def display(ready, legacy):
    if legacy:
        return "waiting"
    if ready:
        return "waiting"
    return "waiting"
""",
        "Only a ready non-legacy job should say 'done'. Keep 'waiting' in every other case.",
        [(True, False), (True, True), (False, False), (False, True)],
        ["done", "waiting", "waiting", "waiting"],
    ),
}
TASKS = ("name", "format", "tag", "status")


def spec(k, refs):
    if k not in BRANCHES:
        return (
            PINS[k]["before"],
            message(k, "literal", refs[k])[2],
            refs[k]["cases"],
            refs[k]["fixed"],
        )
    src, note, args, answers = BRANCHES[k]
    q = ["f" + repr(v) for v in args]
    text = note + f"\nExample via test adapter {q[0]} expected {answers[0]!r}.\n" + src.rstrip()
    return snippet(src, "display"), text, q, [["return", repr(a)] for a in answers]


def counted(s, triple):
    text = s["body"]
    old, new, n = triple
    if (
        type(n) is not int
        or not 2 <= n <= 64
        or type(old) is not str
        or not old
        or type(new) is not str
        or old == new
    ):
        raise ValueError("shape")
    if "\n" in old + new or len(old) + len(new) > 4096:
        raise ValueError("line")
    fn = function(text)
    if any(
        isinstance(
            node,
            (
                ast.ClassDef,
                ast.Lambda,
                ast.AsyncFunctionDef,
                ast.ListComp,
                ast.DictComp,
                ast.GeneratorExp,
                ast.SetComp,
            ),
        )
        or (isinstance(node, ast.FunctionDef) and node is not fn)
        for node in ast.walk(fn)
    ):
        raise ValueError("nested scope")
    # Convert AST byte offsets to source character offsets including method indentation.
    lead = len(text) - len(text.lstrip(" \t"))
    lines = text.split("\n")
    starts = set()
    for node in ast.walk(fn):
        if not (
            (isinstance(node, ast.Attribute) and type(node.ctx) is ast.Load)
            or (isinstance(node, ast.Constant) and type(node.value) is str)
        ):
            continue
        if node.lineno != node.end_lineno or node.lineno + s["start"] - 1 in s["omit"]:
            continue
        index = node.lineno - 1
        raw = lines[index][lead:].encode()
        if raw[node.col_offset : node.end_col_offset] != old.encode():
            continue
        where = sum(len(v) + 1 for v in lines[:index]) + lead + len(raw[: node.col_offset].decode())
        starts.add(where)
    first = bounds(s)
    actual = set()
    at = text.find(old, first)
    while at != -1:
        actual.add(at)
        at = text.find(old, at + 1)
    if len(actual) != n or actual != starts:
        raise ValueError("count or boundary")
    if len(text) + n * (len(new) - len(old)) > 32768:
        raise ValueError("size")
    edits = []
    for i, line in enumerate(lines):
        if old in line and any(text.count("\n", 0, x) == i for x in starts):
            edits.append([s["start"] + i, line.replace(old, new)])
    return apply_to(s, dump(edits))


def parse(key, s, style, answer):
    try:
        pairs = load(answer)
        if (
            style == "counted"
            and type(pairs) is list
            and len(pairs) == 1
            and type(pairs[0]) is list
            and len(pairs[0]) == 3
        ):
            return "counted", counted(s, pairs[0])
        if key not in BRANCHES:
            return "unique", decode(key, "literal", answer)[0]
        if (
            type(pairs) is not list
            or not 1 <= len(pairs) <= 64
            or any(
                type(p) is not list
                or len(p) != 2
                or any(type(x) is not str for x in p)
                or any(x in p[1] for x in "\0\x0c\x0b\r")
                for p in pairs
            )
        ):
            raise ValueError("shape")
        return "unique", literal(s, pairs)
    except (ValueError, SyntaxError, TypeError, OverflowError, RecursionError) as e:
        return str(e)[:70], None


def plan(refs):
    for i, key in enumerate(TASKS):
        for m in (i % 2, 1 - i % 2):
            for z in (0, 1):
                style = ("unique", "counted")[(i + m + z) % 2]
                parts = (SYSTEM, RULE if style == "counted" else LITERAL, spec(key, refs)[1])
                yield (
                    dict(key=key, model=MODELS[m], style=style, prompt=identity(dump(parts))),
                    parts,
                )


def live(root):
    refs = references()
    path = root / "counted.jsonl"
    prior = records(path) if path.exists() else []
    with connected() as client, path.open("a") as f:
        for i, (meta, (system, dev, prompt)) in enumerate(plan(refs)):
            if i < len(prior):
                require(meta.items() <= prior[i].items(), "pilot order")
                continue
            r = meta | client.session(meta["model"], prompt, [], system, dev, disabled, max_calls=0)
            print(dump(r), file=f, flush=True)
            print(i + 1, r["key"], r["model"], r["style"], r["steps"], r["output"], flush=True)


def grade(root):
    refs = references()
    archive = (RUNTIME / "wasi.zip").resolve()
    rows = records(root / "counted.jsonl")
    out = []
    with TemporaryDirectory() as d, chdir(d):
        RUNTIME.mkdir(parents=True)
        if archive.exists():
            copyfile(archive, RUNTIME / "wasi.zip")
        engine = Engine()
        for (meta, _), r in zip(plan(refs), rows, strict=True):
            require(meta.items() <= r.items(), "pilot order")
            k = r["key"]
            s, _, q, _ = spec(k, refs)
            kind, body = parse(k, s, r["style"], r["reply"])
            observed = None
            if body is not None:
                if k in BRANCHES:
                    observed = engine.run("timestamp", body + "\nis_timestamp = display", q)
                else:
                    observed = engine.run(k, body, q)
            out.append(dict(record=identity(dump(r)), kind=kind, observed=observed))
            print(k, r["style"], kind, flush=True)
    dest = root / "counted-grades.jsonl"
    data = "".join(dump(r) + "\n" for r in out)
    if dest.exists():
        require(dest.read_text() == data, "drift")
    else:
        dest.write_text(data)


def analyze(root):
    refs = references()
    result = []
    for (meta, _), r, g in zip(
        plan(refs),
        records(root / "counted.jsonl"),
        records(root / "counted-grades.jsonl"),
        strict=True,
    ):
        require(
            meta.items() <= r.items()
            and g["record"] == identity(dump(r))
            and r["calls"] == 0
            and len(r["steps"]) == 1
            and r["output"] > 0
            and 0 <= r["steps"][0][1] <= r["steps"][0][0],
            "pilot binding",
        )
        k = r["key"]
        s, _, q, ref = spec(k, refs)
        kind, body = parse(k, s, r["style"], r["reply"])
        obs = g["observed"]
        require(
            kind == g["kind"]
            and (
                (obs is None and body is None)
                or (body is not None and type(obs) is list and len(obs) == len(q))
            ),
            "pilot grade",
        )
        result.append(
            dict(
                **meta,
                kind=kind,
                passed=obs == ref,
                input=r["steps"][0][0],
                output=r["output"],
                tokens=r["steps"][0][0] + r["output"],
                protected_failure=k in BRANCHES
                and obs is not None
                and any(
                    o != v
                    for x, o, v in zip(q, obs, ref, strict=True)
                    if (x.endswith("False)") if k == "format" else x != q[0])
                ),
            )
        )
    return result


if __name__ == "__main__":
    root = Path(sys.argv[2])
    if sys.argv[1] == "live":
        live(root)
    elif sys.argv[1] == "grade":
        grade(root)
    print(json.dumps(analyze(root), indent=2)) if sys.argv[1] != "live" else None
