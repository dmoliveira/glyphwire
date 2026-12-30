"""Read one trusted GitHub Actions run attempt from stdin. Makes no network requests."""

import argparse
import sys

from glyphwire._json import MAX_BYTES, dump, load
from glyphwire.job_page import answer, prepare, source

__all__ = ["answer", "prepare", "source"]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=int)
    p.add_argument("attempt", type=int)
    p.add_argument("question")
    args = p.parse_args()
    try:
        page = load(sys.stdin.buffer.read(MAX_BYTES + 1).decode())
    except ValueError:
        p.error("expected one bounded JSON reply")
    print(dump(answer(args.run, args.attempt, page, args.question)))
