"""Measure fresh processes with local archives and verify identical evidence."""

import json
import subprocess
import sys
from time import perf_counter

from .operations import OUT

if __name__ == "__main__":
    reference = (OUT / "corpus.json").read_bytes()
    seconds = []
    for _ in range(5):
        start = perf_counter()
        raw = subprocess.check_output([sys.executable, "-m", "bench.operation_coverage.corpus"])
        subprocess.run(
            [
                sys.executable,
                "-c",
                "from bench.operation_coverage.study import evidence; evidence()",
            ],
            check=True,
        )
        seconds.append(round(perf_counter() - start, 6))
        if raw != reference:
            raise ValueError("corpus drift")
    print(json.dumps({"seconds": seconds}, indent=2))
