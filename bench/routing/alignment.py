"""Exploratory offline control. Spelling is evidence, never proof of intent."""

import ast
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from ..dispatch.study import ROOT
from .source import TASKS, sample


def hint(value):
    if isinstance(value, ast.Name):
        return value.id
    if isinstance(value, ast.Attribute):
        return value.attr


def paired(values, allowed):
    """Use at least one exact, unopposed correspondence."""
    direct = sum(v == a for v, a in zip(values, allowed, strict=True))
    reverse = sum(v == a for v, a in zip(values, allowed[::-1], strict=True))
    if bool(direct) == bool(reverse):
        return None
    return allowed if direct else allowed[::-1]


def audit(task, pins=None):
    if pins is None:
        live = set(sample(task)[0])
        archive = ROOT / TASKS[task]
    else:
        live = set()
        archive = ROOT / task
        if sha256(archive.read_bytes()).hexdigest() != pins[task]:
            raise ValueError("archive drift")
    result = {"live": Counter(), "other": Counter()}
    with ZipFile(archive) as z:
        for p in sorted(z.namelist()):
            if not p.endswith(".py"):
                continue
            for c in ast.walk(ast.parse(z.read(p))):
                if (
                    not isinstance(c, ast.Call)
                    or len(c.keywords) < 2
                    or any(not k.arg for k in c.keywords)
                ):
                    continue
                site = (p, c.lineno, c.col_offset, ast.unparse(c.func))
                counts = result["live" if site in live else "other"]
                pair = c.keywords[:2]
                expected = [k.arg for k in pair]
                values = [hint(k.value) for k in pair]
                guess = paired(values, sorted(expected))
                counts["pairs"] += 1
                if guess:
                    counts["proposed"] += 1
                    counts["wrong"] += int(guess != expected)
                    if values == guess:
                        counts["both"] += 1
                        counts["both_wrong"] += int(guess != expected)
    return result


def sweep(pins=None):
    packages = {t: audit(t, pins) for t in (pins or TASKS)}
    return dict(
        packages=packages,
        totals={
            k: {
                field: sum(v[k][field] for v in packages.values())
                for field in ("pairs", "proposed", "wrong", "both", "both_wrong")
            }
            for k in ("live", "other")
        },
    )


if __name__ == "__main__":
    import sys

    pins = (
        json.loads(Path(__file__).with_name("holdout.json").read_text())
        if "--holdout" in sys.argv
        else None
    )
    print(json.dumps(sweep(pins), indent=2))
