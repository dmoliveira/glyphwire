"""Print a read-only, numbered local module view. Never import or change the supplied module."""

import argparse
import sys
from pathlib import Path

from glyphwire._json import check_text

from .study import visible


def render(text, full=False):
    check_text(text)
    if "\r" in text or len(text.splitlines()) != len(text.split("\n")) - int(text.endswith("\n")):
        raise ValueError("expected LF line endings")
    compile(text, "<view>", "exec")
    lines = visible(text, "full" if full else "trim")
    return "\n".join(f"{i}|{line}" for i, line in lines.items())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--full", action="store_true", help="Keep comments, blanks and docstrings.")
    parser.add_argument(
        "--counts", action="store_true", help="Count visible tokens with optional tiktoken."
    )
    args = parser.parse_args()
    try:
        if args.file.is_symlink() or not args.file.is_file():
            raise ValueError("regular files only")
        with args.file.open("rb") as f:
            source = f.read(1048577).decode("utf-8")
        if args.counts:
            try:
                import tiktoken
            except ImportError:
                parser.error("install the optional tiktoken dependency for --counts")
            full, trim = render(source, True), render(source)
            for name in ("cl100k_base", "o200k_base"):
                enc = tiktoken.get_encoding(name)
                a, b = [len(enc.encode_ordinary(s)) for s in (full, trim)]
                print(name, "full", a, "trim", b, "saved", a - b)
        else:
            print(render(source, args.full))
    except (OSError, UnicodeError, ValueError, SyntaxError, RecursionError, OverflowError) as err:
        print(str(err)[:180], file=sys.stderr)
        raise SystemExit(2) from None


if __name__ == "__main__":
    main()
