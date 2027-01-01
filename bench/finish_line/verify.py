"""Offline verification of all registered runs, logical outcomes and robustness checks."""

import argparse
import json

from . import audit, regression, report, spellings
from .study import OUT, REPEAT


def require(name, result):
    expected = json.loads((OUT / (name + ".json")).read_text())
    if json.dumps(expected, sort_keys=True, allow_nan=False) != json.dumps(
        result, sort_keys=True, allow_nan=False
    ):
        raise ValueError("archive replay differs: " + name)
    print(name, "verified", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--existing",
        action="store_true",
        help="Rerun the existing project test classes on surviving variants",
    )
    ap.add_argument(
        "--tokens",
        action="store_true",
        help="Require tiktoken and repeat the two diagnostic token counts",
    )
    args = ap.parse_args()
    a = report.analyze((OUT / "trials.jsonl").read_text())
    require("summary", a)
    b = report.analyze((OUT / "repeat.jsonl").read_text(), arms=REPEAT)
    require("repeat", b)
    require("combined", report.combined(a, b))
    require("audit", audit.inspect())
    require("spellings", spellings.review())
    if args.existing:
        require("existing", regression.replay())
    if args.tokens:
        require("diagnostics", audit.cost())


if __name__ == "__main__":
    main()
