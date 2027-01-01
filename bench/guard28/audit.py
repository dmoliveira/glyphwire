"""Retrospective lexical coverage of 57 logged checks, including repeated attempts."""

import json
import re
import sys
from collections import Counter

from glyphwire._json import load

from ..fallback.protocol import PINS
from ..recovery27.report import OUT as PREVIOUS
from ..recovery27.report import local_checks
from .study import OUT, require

SUBJECT = re.compile(r"^\s*(?:and|or|if|elif)\s+isinstance\(\s*([A-Za-z_]\w*)\s*,")


def audit():
    cache = load((PREVIOUS / "reserved.json").read_text())
    groups = Counter()
    coverage = Counter()
    details = []
    for i, (k, raw, g) in enumerate(local_checks(PREVIOUS)):
        status = "local"
        if not g["failed"]:
            status = "reserved" if cache[k + "/" + g["patch"]]["failed"] else "passed"
        groups[status] += 1
        if not g["patch"]:
            continue
        t = PINS[k]["snippet"]
        lines = t["body"].splitlines()
        hits = []
        for n, text in load(raw):
            if len(text.splitlines()) != 1:
                continue
            before = SUBJECT.match(lines[n - t["start"]])
            after = SUBJECT.match(text)
            if before and after:
                hits.append(dict(line=n, old=before[1], new=after[1]))
        if hits:
            coverage[status] += 1
            details.append(
                dict(
                    index=i,
                    task=k,
                    status=status,
                    hits=hits,
                    alert=any(x["old"] != x["new"] for x in hits),
                )
            )
    return dict(all=dict(groups), covered=dict(coverage), details=details)


if __name__ == "__main__":
    path = OUT / "audit.json"
    result = audit()
    if "--check" in sys.argv:
        require(result == json.loads(path.read_text()), "audit")
    else:
        path.write_text(json.dumps(result, indent=2) + "\n")
    print(result["all"], result["covered"], [r for r in result["details"] if r["alert"]])
