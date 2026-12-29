"""Fast token counts, explicit break-even and codec latency. No inference."""

import argparse
import importlib.metadata
import json
import math
import platform
import string
import subprocess
import sys
import time
from pathlib import Path

from glyphwire import Action, decode, encode
from glyphwire._json import dump
from glyphwire.actions import LETTER
from glyphwire.guide import EXAMPLES
from glyphwire.records import HINT, counter, optimize, pack, select, unpack

from .languages import instructions, parse, render
from .stats import percentile, saving
from .tasks import tasks

STYLES = ("english", "json", "brief", "letters")


def costs(count):
    labels = {}
    for op, letter in LETTER.items():
        if op in ("hold", "done", "answer"):
            continue
        labels[op] = "".join(c for c in string.ascii_uppercase if count(letter + c) == 1)
    frames = []
    for key, (_, a) in EXAMPLES.items():
        row = {}
        for style in STYLES:
            text = render(a, style)
            if parse(text, style) != a:
                raise ValueError("action round trip")
            row[style] = count(text)
        frames.append({"op": key, "wire": encode(a), **row})
    # Charge one shared primer per request in a controlled workload.
    batches = []
    actions = [
        Action("read", "B"),
        Action("patch", "B", 2, "    return x + 1"),
        Action("test", "B"),
        Action("done"),
    ]
    for repeat in (1, 2, 4, 8, 16):
        tokens = {}
        for style in STYLES:
            primer = instructions(["read", "patch", "test", "done"], style)
            tokens[style] = count(primer) + repeat * sum(count(render(a, style)) for a in actions)
        batches.append({"cycles": repeat, **tokens})
    tables = []
    for family in ("lookup", "handoff"):
        for t in tasks(4, families=[family]):
            for n in (1, len(t.rows)):
                rows = t.rows[:n]
                original = dump(rows)
                packed = pack(rows)
                if dump(unpack(packed)) != original:
                    raise ValueError("table round trip")
                choice = select(original, count)
                # Strong structural baseline with one schema, all JSON.
                array = dump(
                    {"columns": list(rows[0]), "rows": [list(row.values()) for row in rows]}
                )
                tables.append(
                    {
                        "task": t.key,
                        "rows": n,
                        "json": count(original),
                        "array_json": count(array),
                        "table": count(packed),
                        "with_hint": count(HINT + packed),
                        "selected": choice.after,
                        "mode": choice.kind,
                        "auto": optimize(original, count).after,
                    }
                )
    examples = {
        s: count(s)
        for s in (
            "Read lines 20 through 40 of file 7.",
            "read 7 20 40",
            "R 7 20 40",
            "R7 20 40",
            "RA 20 40",
            "read A",
            "RA",
            "H",
            "STOP",
            "OK",
            "GE18",
            ">=18",
            "x>=18",
            "x >= 18",
        )
    }
    skill = Path(__file__).resolve().parents[1] / "skills" / "glyphwire" / "SKILL.md"
    skill_cost = count(skill.read_text())
    saving_per_set = sum(frame["brief"] - frame["letters"] for frame in frames)
    tax = {
        "raw_skill_tokens": skill_cost,
        "examples_per_set": len(frames),
        "tokens_saved_per_set_vs_brief": saving_per_set,
        "sets_for_one_skill_load": math.ceil(skill_cost / saving_per_set)
        if saving_per_set > 0
        else None,
    }
    return {
        "overhead": tax,
        "lowercase_single_tokens": "".join(k for k in string.ascii_lowercase if count(k) == 1),
        "examples": examples,
        "one_token_handles": labels,
        "actions": frames,
        "batches": batches,
        "tables": tables,
    }


def latency(function, iterations):
    times = []
    for _ in range(5):
        function()
    for _ in range(iterations):
        start = time.perf_counter_ns()
        function()
        times.append((time.perf_counter_ns() - start) / 1000)
    return {f"p{q}_us": round(percentile(times, q / 100), 3) for q in (50, 95, 99)}


def measure(rounds, cold):
    count = counter()
    line = Action("patch", "A", 2, "    return x < 5")
    data = dump(tasks(1, families=["lookup"], start=3)[0].rows)
    hot = {
        "action_roundtrip": latency(lambda: decode(encode(line)), rounds * 10),
        "select_20_rows": latency(lambda: optimize(data, count), rounds),
    }
    if cold:
        expected = optimize(data, count).text.encode()
        samples = []
        for _ in range(cold):
            start = time.perf_counter()
            out = subprocess.check_output(
                [sys.executable, "-m", "glyphwire", "filter"], input=data.encode()
            )
            samples.append(round(1000 * (time.perf_counter() - start), 2))
            if out != expected:
                raise ValueError("CLI mismatch")
        hot["cold_cli_ms"] = samples
    return hot


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    p.add_argument("--rounds", type=int, default=50)
    p.add_argument("--cold", type=int, default=0)
    p.add_argument(
        "--local", action="store_true", help="also measure the running model's tokenizer"
    )
    opt = p.parse_args()
    if opt.rounds < 1 or opt.cold < 0:
        p.error("expected positive rounds and nonnegative cold launches")
    counts = {name: costs(counter(name)) for name in ("o200k_base", "cl100k_base")}
    if opt.local:
        from .local import Local

        client = Local()
        name = Path(client.request("/props")["model_path"]).name
        counts[name] = costs(lambda x: len(client.tokens(x)))
    results = {
        "platform": platform.system() + " " + platform.release() + " " + platform.machine(),
        "python": platform.python_version(),
        "tiktoken": importlib.metadata.version("tiktoken"),
        "rounds": opt.rounds,
        "counts": counts,
        "latency": measure(opt.rounds, opt.cold),
    }
    if opt.out:
        opt.out.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    for name, stats in counts.items():
        totals = {k: sum(a[k] for a in stats["actions"]) for k in STYLES}
        large = [t for t in stats["tables"] if t["rows"] > 1]
        print(
            name,
            "actions",
            totals,
            "table savings including hint",
            saving(sum(t["json"] for t in large), sum(t["selected"] for t in large)),
            "%",
        )
    print(dump(results["latency"]))


if __name__ == "__main__":
    main()
