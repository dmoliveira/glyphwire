"""Isolated payload probes for the six predeclared transfer families."""

import argparse
import json
from pathlib import Path

from glyphwire import counter, expand_compact

from .live import signature
from .variety import FAMILIES, cases, payload, request

SEED = 4099
N = 16


def probe():
    items = cases(N, SEED, FAMILIES, 0)
    observed = []
    summary = {}
    for encoding in ("cl100k_base", "o200k_base"):
        count = counter(encoding)
        by_kind = {}
        for t in items:
            raw = payload(t)
            history, packet = request(t, "wire", count)
            text = history[-1]["content"]
            restored = expand_compact(text, packet) if packet != "raw" else text
            before, after = count(raw), count(text)
            if restored != raw or after > before or (packet != "raw" and before - after < 8):
                raise ValueError("unverified filter choice")
            s = by_kind.setdefault(t.family, {"n": 0, "changed": 0, "before": 0, "after": 0})
            s["n"] += 1
            s["changed"] += int(packet != "raw")
            s["before"] += before
            s["after"] += after
            observed.append(
                dict(
                    encoding=encoding,
                    task=t.key,
                    family=t.family,
                    packet=packet,
                    before=before,
                    after=after,
                )
            )
        summary[encoding] = by_kind
    return {
        "cases_sha256": signature(items),
        "seed": SEED,
        "per_family": N,
        "summary": summary,
        "observations": observed,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    result = probe()
    if args.out:
        with args.out.open("x") as output:
            json.dump(result, output, separators=(",", ":"))
            output.write("\n")
    print(json.dumps(result["summary"], indent=2))
