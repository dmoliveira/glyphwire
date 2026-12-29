"""Verify the counts-only client receipts and refresh the installer comparison."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from glyphwire.records import counter

from . import provider_fixtures as pf
from .delivery import BASE_HOSTS, HOSTS, Check, dumps, require

# Keep the historical 90 observations tied to the version that produced them.
RECEIPT_VERSION = "0.3.0"
ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/client-delivery.json"
SITE = ROOT / "docs/install/index.html"
REPORT = ROOT / "docs/delivery.md"
START, END = "<!-- receipt-table -->", "<!-- /receipt-table -->"
MARK = '<script type="application/json" id="deliveryData">'


def check_keys(row):
    """Only allow the counts, version and flags produced by the loopback check."""
    keys = set("host version mode rows requests model_calls first_request_probe".split())
    if row["mode"] == "denied":
        keys.add("denied")
    elif row["mode"] == "legacy-array":
        keys.add("legacy_rejected")
    else:
        keys.update(
            "content_bytes content_probe restored raw_followup_probe compact_followup_probe".split()
        )
    if row["host"] == "gemini":
        keys.add("skill_in_request")
        if row["mode"] != "legacy-array":
            keys.add("untrusted_context")
    if row["host"] in pf.COPILOT_HOSTS:
        keys.update(("skill_in_request", "tool_count"))
        single = row["host"] == "copilot-only"
        require(
            type(row["tool_count"]) is int
            and (row["tool_count"] == 1 if single else row["tool_count"] > 1)
            and row["skill_in_request"] is (not single),
            "unexpected Copilot tools or skill",
        )
    if row["host"] == "dsh" and "skill_in_request" in row:
        keys.add("skill_in_request")
    if row["host"] == "opencode":
        keys.add("auxiliary_probe")
    require(set(row) == keys, "unexpected receipt fields")
    version = row["version"]
    if row["host"] == "opencode":
        version = version.removeprefix("opencode v")
    require(
        re.fullmatch(
            r"(?:codex-cli )?[0-9]+\.[0-9]+\.[0-9]+(?:-rc\.[0-9]+| \(Claude Code\))?",
            version,
        ),
        "unexpected version",
    )


def projected(row):
    first = row["first_request_probe"] + row.get("auxiliary_probe", 0)
    return row["raw_followup_probe"] + first, row["compact_followup_probe"] + first


def markdown(data):
    labels = {
        "codex": "Codex CLI",
        "claude": "Claude Code",
        "dsh": "DeepSeek Harness",
        "gemini": "Gemini CLI",
        "opencode": "OpenCode",
        "copilot": "GitHub Copilot CLI",
        "copilot-only": "GitHub Copilot CLI",
    }
    mode = {"claude": " · bare", "dsh": " · headless", "copilot-only": " · demo only"}
    lines = [
        "| Client and setup | 12 records, estimated change | 128 records, estimated change |",
        "|---|---:|---:|",
    ]
    for platform in ("macOS arm64", "Debian 13 arm64"):
        run = next(
            d
            for d in data
            if d["release"] == RECEIPT_VERSION and d["platform"] == platform and d["run"] == 1
        )
        for name in HOSTS if platform.startswith("macOS") else ("codex",):
            rows = sorted(
                [r for r in run["observations"] if r["mode"] == "filtered" and r["host"] == name],
                key=lambda x: x["rows"],
            )
            version = rows[0]["version"].removeprefix("codex-cli ").removesuffix(" (Claude Code)")
            if name == "opencode":
                version = version.removeprefix("opencode v")
            title = f"{labels[name]} {version}{mode.get(name, '')} · {platform}"
            cells = [title]
            for row in rows:
                a, b = projected(row)
                cells.append(f"{a:,} → {b:,} · {100 * (1 - b / a):.1f}%")
            lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def project(data, count):
    """Check archived coverage. Full client prompts are deliberately never archived."""
    current = {}
    known = set()
    sizes = (12, 128)
    fixtures = {
        (host, n): Check(host, "filtered", count, n) for host in ("gemini", "codex") for n in sizes
    }
    historical = {"0.2.0", "0.2.1"}
    for capture in data:
        require(
            set(capture) == {"release", "platform", "run", "observations"},
            "unexpected capture fields",
        )
        target = (capture["release"], capture["platform"], capture["run"])
        require(target not in known, "duplicate client capture")
        known.add(target)
        require(capture["platform"] in ("macOS arm64", "Debian 13 arm64"), "unknown platform")
        mac = capture["platform"].startswith("macOS")
        clients = BASE_HOSTS if capture["release"] in historical else HOSTS
        expected = [
            (h, n, m)
            for h in (clients if mac else ("codex",))
            for n in sizes
            for m in ("control", "filtered", "denied")
            if m != "denied" or h == "codex"
        ]
        rows = capture["observations"]
        require(
            Counter((r["host"], r["rows"], r["mode"]) for r in rows) == Counter(expected),
            "unexpected client coverage",
        )
        for row in rows:
            check_keys(row)
            name, mode, n = row["host"], row["mode"], row["rows"]
            first = row["first_request_probe"]
            extra = row.get("auxiliary_probe", 0)
            require(
                type(extra) is int
                and (extra > 0 if name == "opencode" else "auxiliary_probe" not in row),
                "missing or unexpected auxiliary request",
            )
            if capture["release"] not in historical and name in ("dsh", "gemini", "copilot"):
                require(row["skill_in_request"] is True, "no project skill")
            if name == "gemini":
                require(row["untrusted_context"] is True, "missing untrusted context")
            require(
                row["model_calls"] == 0
                and row["requests"] == 2 + int(extra > 0)
                and type(first) is int
                and first > 0,
                "request accounting",
            )
            if mode == "denied":
                require(
                    row.get("denied") is True and "restored" not in row, "missing negative control"
                )
                continue
            fixture = fixtures["gemini" if name == "gemini" else "codex", n]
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

            def quoted(text, name=name):
                return dumps(pf.START + text + pf.END) if name == "gemini" else dumps(text)

            # Only swap the quoted text field in an otherwise identical JSON request.
            require(
                a - b == count(quoted(fixture.source)) - count(quoted(fixture.filtered)),
                "unexpected text delta",
            )
            if target == (RECEIPT_VERSION, "macOS arm64", 1) and mode == "filtered":
                current.setdefault(name, {})[str(n)] = {
                    "base": a + first + extra,
                    "compact": b + first + extra,
                    "text": [count(fixture.source), count(fixture.filtered)],
                }
    require(
        (RECEIPT_VERSION, "Debian 13 arm64", 1) in known and set(current) == set(HOSTS),
        "missing release checks",
    )
    require(
        known
        == {
            (release, platform, 1)
            for release in ("0.2.0", "0.2.1", RECEIPT_VERSION)
            for platform in ("macOS arm64", "Debian 13 arm64")
        }
        | {("0.2.0", "macOS arm64", 2)},
        "unexpected or missing historical capture",
    )
    return current


def verify_legacy(row):
    check_keys(row)
    require(
        row["host"] == "gemini"
        and row["rows"] == 12
        and row["mode"] == "legacy-array"
        and row["legacy_rejected"] is True
        and "restored" not in row
        and row["requests"] == 2
        and row["model_calls"] == 0
        and row["skill_in_request"] is True
        and type(row["first_request_probe"]) is int
        and row["first_request_probe"] > 0,
        "missing Gemini negative control",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", action="store_true", help="refresh the inline receipt projection"
    )
    args = parser.parse_args()
    data = json.loads(ARCHIVE.read_text(encoding="utf-8"))
    verify_legacy(json.loads(ARCHIVE.with_name("gemini-legacy.json").read_text()))
    content = dumps(project(data, counter()))
    html = SITE.read_text(encoding="utf-8")
    require(html.count(MARK) == 1, "missing or duplicated comparison")
    before, rest = html.split(MARK)
    original, after = rest.split("</script>", 1)
    notes = REPORT.read_text(encoding="utf-8")
    require(notes.count(START) == notes.count(END) == 1, "missing receipt table markers")
    top, section = notes.split(START)
    original_table, bottom = section.split(END)
    latest = "\n" + markdown(data) + "\n"
    if args.write:
        REPORT.write_text(top + START + latest + END + bottom, encoding="utf-8")
        SITE.write_text(before + MARK + content + "</script>" + after, encoding="utf-8")
    else:
        require(
            original_table == latest,
            "stale markdown table, run python -m bench.delivery_report --write",
        )
        require(content == original, "run python -m bench.delivery_report --write")
    print(
        sum(len(x["observations"]) for x in data),
        "scripted checks verified across",
        len(data),
        "client captures.",
    )


if __name__ == "__main__":
    main()
