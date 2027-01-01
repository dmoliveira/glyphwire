"""Exploratory replay of two narrow format repairs. Never used in either live policy."""

import json
import re
import sys
from pathlib import Path

from glyphwire._json import dump, load

from ..upstream.patches import identity
from .checks import check
from .guest import Engine
from .ledger import jobs
from .protocol import parse


def canonical(key, raw):
    """Allow only a quoted, canonical ASCII representation of a legal line number."""
    if parse(key, raw)["status"] != "address":
        return None
    edits = load(raw)
    for pair in edits:
        if type(pair) is not list or len(pair) != 2 or type(pair[1]) is not str:
            return None
        if type(pair[0]) is int:
            continue
        if type(pair[0]) is not str or not re.fullmatch("[1-9][0-9]{0,6}", pair[0]):
            return None
        pair[0] = int(pair[0])
    result = dump(edits)
    return result if parse(key, result)["status"] == "valid" else None


def correction(key, raw):
    corrected = canonical(key, raw)
    if corrected is not None:
        return "decimal", corrected
    if parse(key, raw)["status"] == "json" and raw.rstrip().endswith("]"):
        prefix = raw.rstrip()[:-1]
        if parse(key, prefix)["status"] == "valid":
            return "bracket", prefix
    return None, None


def replay(raw):
    engine = None
    rows = []
    for attempts in jobs(raw):
        for r in attempts:
            kind, normalized = correction(r["task"], r["reply"])
            if normalized is None:
                continue
            if engine is None:
                engine = Engine()
            a, b = (check(engine, r["task"], normalized, hidden) for hidden in (False, True))
            rows.append(
                dict(
                    job=r["job"],
                    attempt=r["attempt"],
                    original=identity(r["reply"]),
                    kind=kind,
                    normalized=normalized,
                    gate=a,
                    hidden=b,
                )
            )
    return rows


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1]).read_text()), indent=2))
