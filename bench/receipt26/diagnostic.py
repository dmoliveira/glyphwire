"""Post hoc sensitivity check. Never substitutes an untested final answer in the main study."""

import ast
import sys
from pathlib import Path

from glyphwire._json import dump, load

from ..fallback.ledger import outcome, require
from ..fallback.protocol import PINS, parse
from ..upstream.patches import apply_to, function
from .grade import sessions
from .study import Engine, check


def diagnostic(root, execute=False):
    path = root / "diagnostic.json"
    stored = {} if execute else load(path.read_text())
    engine = Engine() if execute else None
    result = {}
    for r, state, _ in sessions(root):
        if state.resolve(r["arm"], r["reply"])[0] != "mismatch":
            continue
        k = r["task"]
        key = "/".join([k, r["model"], r["arm"]])
        raw = r["reply"]
        if not parse(k, raw)["patch"]:
            result[key] = dict(valid=False)
            continue
        original = PINS[k]["snippet"]
        before, after = [apply_to(original, x) for x in (state.attempts[-1][0], raw)]
        same = ast.dump(function(before)) == ast.dump(function(after))
        gates = []
        for hidden in (False, True):
            g = check(engine, k, raw, hidden) if execute else stored[key]["grades"][int(hidden)]
            outcome(g, k, raw, hidden)
            gates.append(g)
        result[key] = dict(
            valid=True, same_ast=same, grades=gates, passed=all(not g["failed"] for g in gates)
        )
        print(key, "same AST", same, "passed", result[key]["passed"], flush=True)
    if execute:
        path.write_text(dump(result) + "\n")
    else:
        require(stored == result, "diagnostic drift")


if __name__ == "__main__":
    diagnostic(Path(sys.argv[1]), "--execute" in sys.argv)
