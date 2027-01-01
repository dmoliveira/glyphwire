"""Read-only monitoring. Never infer reserved success from a local pass."""

import sys
from collections import Counter
from pathlib import Path

from .grade import replay
from .study import MODELS, read, rows, schedule


def progress(root):
    index = read()
    counts = Counter()
    for m in range(len(MODELS)):
        plan = list(schedule(m))
        for i, r in enumerate(rows(root, m)):
            state, _ = replay(r, plan[i][0], index[r["task"]])
            counts[state.resolve(r["arm"], r["reply"])[0]] += 1
            counts["sessions"] += 1
            counts["turns"] += len(r["steps"])
            counts["calls"] += r["calls"]
            counts["checks"] += len(state.attempts)
            counts["cache_reads"] += sum(int(c > 0) for _, c in r["steps"])
            counts["cached_tokens"] += sum(c for _, c in r["steps"])
    return dict(counts)


if __name__ == "__main__":
    print(progress(Path(sys.argv[1])))
