"""Answer a known F821 location question locally from one Ruff stdin report."""

import argparse
import re
import sys

from glyphwire import lookup
from glyphwire._json import MAX_BYTES, load
from glyphwire.records import MAX_ROWS


def locate(text, name):
    """One exact name in a single file. Do not parse free-form questions."""
    if type(name) is not str or not name.isidentifier() or len(name.encode("utf-8")) > 256:
        raise ValueError("expected a short Python identifier")
    observations = load(text)
    if type(observations) is not list or len(observations) > MAX_ROWS:
        raise ValueError("expected a bounded Ruff report")
    seen = set()
    rows = []
    for item in observations:
        if type(item) is not dict or item.get("code") != "F821" or item.get("filename") != "-":
            raise ValueError("expected only F821 diagnostics from one stdin file")
        message, loc = item.get("message"), item.get("location")
        found = re.fullmatch(r"Undefined name `([^`]+)`", message) if type(message) is str else None
        if not found or not found[1].isidentifier() or type(loc) is not dict:
            raise ValueError("unsupported diagnostic")
        line, column = loc.get("row"), loc.get("column")
        if not all(type(n) is int and n >= 1 for n in (line, column)):
            raise ValueError("invalid source location")
        key = f"{line}:{column}"
        if key in seen:
            raise ValueError("duplicate diagnostic location")
        seen.add(key)
        rows.append({"id": key, "name": found[1]})
    if sum(r["name"] == name for r in rows) > 1:
        return "MULTIPLE"
    match = lookup(rows, {"name": name})
    return match.split(":")[0] if match else "MISSING"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    args = parser.parse_args()
    try:
        print(locate(sys.stdin.buffer.read(MAX_BYTES + 1).decode("utf-8"), args.name))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
