"""Apply registered questions to old lookup inputs and fresh, real Ruff output."""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from glyphwire import checked_read, counter, lookup
from glyphwire._json import dump, load

from . import diagnostics, host
from .controls import original
from .diagnostics_run import executable
from .diagnostics_tool import lint
from .live import generate_cases, signature
from .stats import saving

OUT = Path("results/reads/tools.json")
ENCODINGS = ("o200k_base", "cl100k_base")


def tables():
    # The original 96 attempts per model were two passes over these same 48 inputs.
    sets = []
    for name in ("coder-lookup", "lookclient"):
        data = json.loads((Path("results") / name / "config.json").read_text())
        tasks = generate_cases(*(data[k] for k in ("layout", "n", "seed", "families", "start")))
        if signature(tasks) != data["cases_sha256"] or data["layout"] != "lookclient":
            raise ValueError("old inputs changed")
        sets.append(tasks)
    if signature(sets[0]) != signature(sets[1]):
        raise ValueError("studies did not use identical inputs")
    for t in sets[0]:
        where = host.arguments(t, "lookclient")["where"]
        raw = original(t)
        frame = {"complete": True, "rows": load(raw), "query": {"select": "id", "where": where}}
        actual = checked_read(frame)
        target = (
            {"status": "missing"}
            if t.expected.ref is None
            else {"status": "answer", "value": t.expected.ref}
        )
        if actual != target or lookup(frame["rows"], where) != t.expected.ref:
            raise ValueError(t.key)
        yield t.key, raw, actual


def lints():
    ruff = executable()
    for t in diagnostics.cases():
        raw = lint(ruff, t.source, "raw")
        data = load(raw)
        if data != load(t.packet("raw")):
            raise ValueError("unexpected Ruff output")
        rows = []
        for error in data:
            match = re.fullmatch(r"Undefined name `([a-z_0-9]+)`", error["message"])
            if not match or error["code"] != "F821":
                raise ValueError("unrecognized diagnostic")
            rows.append({"name": match[1], "line": error["location"]["row"]})
        actual = checked_read(
            {"complete": True, "rows": rows, "query": {"select": "line", "where": {"name": t.name}}}
        )
        target = (
            {"status": "missing"}
            if t.target == "MISSING"
            else (
                {"status": "defer", "reason": "multiple"}
                if t.target == "MULTIPLE"
                else {"status": "answer", "value": int(t.target)}
            )
        )
        if actual != target:
            raise ValueError(t.key)
        yield t.key, raw.rstrip("\n"), actual


def evaluate(data):
    stats = Counter()
    tokens = {enc: Counter() for enc in ENCODINGS}
    digest = hashlib.sha256()
    observed = {}
    for name, raw, actual in data:
        stats[actual["status"]] += 1
        text = dump(actual)
        observed[name] = actual
        digest.update(dump([name, raw, actual]).encode() + b"\n")
        for enc, values in tokens.items():
            count = counter(enc)
            values.update(raw=count(raw), minified=count(dump(load(raw))), reply=count(text))
    for values in tokens.values():
        values.update(saving_vs_minified=saving(values["minified"], values["reply"]))
    return dict(
        n=sum(stats.values()),
        statuses=stats,
        content_tokens=tokens,
        sha256=digest.hexdigest(),
        outcomes=observed,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    data = {
        "lookup": evaluate(tables()),
        "diagnostics": evaluate(lints()),
        "ruff": diagnostics.RUFF,
    }
    if args.write:
        OUT.write_text(json.dumps(data, indent=2) + "\n")
    if data != json.loads(OUT.read_text()):
        raise ValueError("read controls changed")
    for key in ("lookup", "diagnostics"):
        print(key, data[key]["statuses"], data[key]["content_tokens"])


if __name__ == "__main__":
    main()
