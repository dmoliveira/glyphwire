"""Verify the counts-only client receipts and refresh the installer comparison."""

import argparse
import json
from collections import Counter
from pathlib import Path

from glyphwire._version import VERSION
from glyphwire.records import counter

from .delivery import HOSTS, Check, dumps, require

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/client-delivery.json"
SITE = ROOT / "docs/install/index.html"
MARK = '<script type="application/json" id="deliveryData">'


def project(data, count):
    """Check archived coverage. Full client prompts are deliberately never archived."""
    current = {}
    known = set()
    fixtures = {n: Check("codex", "filtered", count, n) for n in (12, 128)}
    for capture in data:
        target = (capture["release"], capture["platform"], capture["run"])
        require(target not in known, "duplicate client capture")
        known.add(target)
        require(capture["platform"] in ("macOS arm64", "Debian 13 arm64"), "unknown platform")
        mac = capture["platform"].startswith("macOS")
        expected = [
            (h, n, m)
            for h in (HOSTS if mac else ("codex",))
            for n in fixtures
            for m in ("control", "filtered", "denied")
            if m != "denied" or h == "codex"
        ]
        rows = capture["observations"]
        require(
            Counter((r["host"], r["rows"], r["mode"]) for r in rows) == Counter(expected),
            "unexpected client coverage",
        )
        for row in rows:
            name, mode, n = row["host"], row["mode"], row["rows"]
            first = row["first_request_probe"]
            require(
                row["model_calls"] == 0
                and row["requests"] == 2
                and type(first) is int
                and first > 0,
                "request accounting",
            )
            if mode == "denied":
                require(
                    row.get("denied") is True and "restored" not in row, "missing negative control"
                )
                continue
            fixture = fixtures[n]
            text = fixture.source if mode == "control" else fixture.filtered
            require(
                row["content_bytes"] == len(text.encode())
                and row["content_probe"] == count(text)
                and row["restored"] is True,
                "fixture mismatch",
            )
            a, b = row["raw_followup_probe"], row["compact_followup_probe"]
            require(
                type(a) is int and type(b) is int and a > b >= count(fixture.filtered),
                "inconsistent projection",
            )
            # Only swap the quoted text field in an otherwise identical JSON request.
            require(
                a - b == count(dumps(fixture.source)) - count(dumps(fixture.filtered)),
                "unexpected text delta",
            )
            if target == (VERSION, "macOS arm64", 1) and mode == "filtered":
                current.setdefault(name, {})[str(n)] = {
                    "base": a + first,
                    "compact": b + first,
                    "text": [count(fixture.source), count(fixture.filtered)],
                }
    require(
        (VERSION, "Debian 13 arm64", 1) in known and set(current) == set(HOSTS),
        "missing release checks",
    )
    return current


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", action="store_true", help="refresh the inline receipt projection"
    )
    args = parser.parse_args()
    data = json.loads(ARCHIVE.read_text(encoding="utf-8"))
    content = dumps(project(data, counter()))
    html = SITE.read_text(encoding="utf-8")
    require(html.count(MARK) == 1, "missing or duplicated comparison")
    before, rest = html.split(MARK)
    original, after = rest.split("</script>", 1)
    if args.write:
        SITE.write_text(before + MARK + content + "</script>" + after, encoding="utf-8")
    else:
        require(content == original, "run python -m bench.delivery_report --write")
    print(
        sum(len(x["observations"]) for x in data),
        "scripted checks verified across",
        len(data),
        "client captures.",
    )


if __name__ == "__main__":
    main()
