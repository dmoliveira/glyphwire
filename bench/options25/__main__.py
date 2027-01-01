"""Read-only helper for an explicitly supplied policy. Never infer option order."""

import argparse

from .cases import render


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "policy",
        choices=("pick", "chain"),
        help="pick the first true flag or apply all enabled steps left to right",
    )
    parser.add_argument("order", nargs=3, metavar="FLAG")
    parser.add_argument("--prose", action="store_true")
    args = parser.parse_args()
    try:
        print(render(args.policy, args.order, "prose" if args.prose else "compact"))
    except ValueError as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
