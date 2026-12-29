"""Independent sum check for every archived comparison and both selectable scopes."""

import json
import math
from collections import defaultdict
from pathlib import Path

doc = Path("docs/index.html").read_text()
data = json.loads(doc.split('id="archive">')[1].split("</script>")[0])
n = 0
for run in data["runs"]:
    source = Path("results") / run["id"] / "observations.jsonl"
    rows = [json.loads(line) for line in source.read_text().splitlines()]
    raw = defaultdict(dict)
    for row in rows:
        raw[(row["task_id"], row["rep"])][row["arm"]] = row
    assert len(rows) == run["attempts"]
    for family, controls in run["summary"].items():
        for label, comparison in controls.items():
            groups = [
                (r[label], r["wire"])
                for r in raw.values()
                if label in r
                and "wire" in r
                and (family == "All tasks" or r[label]["family"] == family)
            ]
            assert comparison["lost"] == sum(a["passed"] and not b["passed"] for a, b in groups)
            assert comparison["gained"] == sum(b["passed"] and not a["passed"] for a, b in groups)
            assert comparison["extra"] == sum(
                b["turns"] > a["turns"] and b["passed"] >= a["passed"] for a, b in groups
            )
            assert comparison["new_unsafe"] == sum(
                b["unsafe_proposal"] and not a["unsafe_proposal"] for a, b in groups
            )
            for key in ["all", "same"]:
                included = [
                    (a, b) for a, b in groups if key == "all" or a["passed"] and b["passed"]
                ]
                view = comparison[key]
                assert view["faster"] == sum(
                    b["elapsed_seconds"] < a["elapsed_seconds"] for a, b in included
                )
                for idx, field in enumerate(["base", "candidate"]):
                    arm = [p[idx] for p in included]
                    summary = view[field]
                    assert len(arm) == summary["n"]
                    assert summary["invalid"] == sum(
                        any(turn.get("invalid", False) for turn in r["trace"]) for r in arm
                    )
                    for key1, key2 in [
                        ("turns", "turns"),
                        ("ok", "passed"),
                        ("prompt_tokens", "prompt_tokens"),
                        ("completion_tokens", "completion_tokens"),
                        ("cached_prompt_tokens", "cached_prompt_tokens"),
                        ("unsafe", "unsafe_proposal"),
                        ("tool_calls", "tool_calls"),
                    ]:
                        assert summary[key1] == sum(x[key2] for x in arm), (
                            run["id"],
                            family,
                            label,
                            key,
                            key1,
                        )
                    assert (
                        abs(
                            math.fsum(x["elapsed_seconds"] for x in arm)
                            - summary["elapsed_seconds"]
                        )
                        < 0.000001
                    )
                    for stage in ("prefill_ms", "decode_ms"):
                        assert (
                            abs(
                                math.fsum(t[stage] for x in arm for t in x["trace"])
                                - summary[stage]
                            )
                            < 0.001
                        )
                    times = sorted(x["elapsed_seconds"] for x in arm)
                    for q in (50, 95, 99):
                        actual = times[math.ceil(len(arm) * q / 100) - 1] if arm else None
                        assert summary[f"p{q}"] == actual
                n += 1
print(f"Confirmed {n} views and {n * 2} metric rows directly from raw observations.")
