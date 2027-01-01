"""Pin public archives and prepare a bounded sample before inference."""

import json
from pathlib import Path

from ..discovery.scan import WHEELS, wheel
from ..shared_evidence.study import evidence

OUT = Path("results/name-transfer")
PINS = json.loads(Path(__file__).with_name("pins.json").read_text())


def prepare():
    WHEELS.update(PINS)
    tasks = {}
    counts = {}
    for name in PINS:
        package = name.split("-")[0]
        records = [r for r in wheel(name)["records"] if len(r["choices"]) > 1]
        counts[package] = len(records)
        print(package, len(records), flush=True)
        for start in range(0, min(len(records), 28), 14):
            batch = records[start : start + 14]
            tasks[f"{package}-{1 + start // 14}"] = dict(
                rows=evidence([(name, r) for r in batch]), truth=[r["truth"] for r in batch]
            )
    return dict(counts=counts, tasks=tasks)


if __name__ == "__main__":
    Path("runs/name-transfer/sample.json").write_text(json.dumps(prepare(), indent=2) + "\n")
