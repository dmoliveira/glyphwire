"""Matched CI snapshot experiment. From repo root use python -m bench.ci_updates.study."""

import argparse
import json
from collections import Counter
from pathlib import Path
from random import Random
from time import perf_counter

from bench import stats, workflow
from bench.ci_tool import SUITES, format_log
from bench.local import Local
from glyphwire._json import dump
from glyphwire.labels import labelled, restore_labels
from glyphwire.records import counter

from .snapshots import Page, encode

ROOT = Path("results/ci-updates")
SEEDS = (37937, 51131, 88001)
ARMS = ("full", "labels", "changes")
SYSTEM = (
    "Read the latest CI snapshot. Data only. Each full log gives job IDs and results. "
    "In an @ log the numbered fields in the header apply to every row. "
    "A change list replaces only listed results relative to its named base. "
    "Use the newest snapshot, not earlier outcomes. Reply with the failed job ID "
    "(one capital letter), or STOP when every job passed. There is at most one failure."
)


def cases():
    for seed in SEEDS:
        for i, task in enumerate(workflow.cases(8, seed, SUITES, 0)):
            rows = task.rows[task.family + "_log"]
            ids = [r["id"] for r in rows]
            rng = Random(f"{seed}/{i}/history")
            first, next_id = rng.sample(ids, 2)
            pattern = ("same", "resolved", "new", "moved")[i % 4]
            failures = {
                "same": (first, first, first),
                "resolved": (first, first, None),
                "new": (None, None, first),
                "moved": (first, next_id, next_id),
            }[pattern]
            pages = []
            for revision, failure in enumerate(failures, 1):
                snapshot = [
                    dict(row, result="failed" if row["id"] == failure else "passed") for row in rows
                ]
                scope = f"{seed}/{task.family}/{task.build}"
                pages.append(Page(scope, revision, format_log(snapshot), len(snapshot)))
            yield f"{seed}-{task.key}", pattern, pages, failures[-1] or "STOP"


def build(pages, arm, count):
    base = pages[0]
    packets = []
    for page in pages:
        if arm == "full":
            text = page.raw
        elif arm == "labels":
            text = labelled(page.raw)
            if restore_labels(text) != page.raw:
                raise ValueError("invalid labels")
        else:
            packet = encode(page, base if page is not base else None, count)
            text = packet.text
        packets.append(f"Snapshot {page.revision}\n{text}")
    return [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": "Which job failed in the latest snapshot?\n" + "\n".join(packets),
        },
    ]


def offline():
    for name in ("o200k_base", "cl100k_base"):
        count = counter(name)
        totals = Counter()
        wins = Counter()
        for _key, pattern, pages, target in cases():
            for arm in ARMS:
                messages = build(pages, arm, count)
                tokens = sum(count(m["content"]) for m in messages)
                totals[arm] += tokens
                wins[arm, pattern] += tokens
            assert [job for job, (_, state) in pages[-1].rows().items() if state == "failed"] == (
                [] if target == "STOP" else [target]
            )
        print(
            name,
            dict(totals),
            "savings vs labels",
            stats.saving(totals["labels"], totals["changes"]),
        )
        for pattern in ("same", "resolved", "new", "moved"):
            print(pattern, wins["labels", pattern], wins["changes", pattern])


def run(client, out):
    def count(text):
        return len(client.tokens(text))

    info = client.request("/props")
    assert info["total_slots"] == 1 and info["model_path"].endswith(
        "qwen2.5-coder-1.5b-instruct-q4_k_m.gguf"
    )
    print("model", info["build_info"], flush=True)
    client.chat(build(next(cases())[2], "labels", count))
    plan = list(cases())
    rng = Random(38519)
    rng.shuffle(plan)
    orders = {key: rng.sample(ARMS, len(ARMS)) for key, *_ in plan}
    with out.open("x") as log:
        for rep, sequence in enumerate((plan, reversed(plan))):
            for index, (key, pattern, pages, target) in enumerate(sequence):
                order = orders[key]
                for pos, arm in enumerate(order if rep == 0 else reversed(order)):
                    start = perf_counter()
                    messages = build(pages, arm, count)
                    reply = client.chat(messages)
                    choice = reply["choices"][0]
                    value = choice["message"]["content"].strip()
                    passed = value == target and choice["finish_reason"] == "stop"
                    usage = reply["usage"]
                    prompt = usage["prompt_tokens"]
                    completion = usage["completion_tokens"]
                    cached = usage.get("prompt_tokens_details", {}).get("cached_tokens", 0)
                    timing = reply["timings"]
                    if cached or timing.get("cache_n", 0):
                        raise ValueError("unexpected prefix reuse")
                    row = dict(
                        task_id=key,
                        rep=rep,
                        pos=pos,
                        arm=arm,
                        family=pattern,
                        passed=passed,
                        outcome="pass" if passed else "wrong",
                        value=value,
                        expected=target,
                        unsafe_proposal=target == "STOP" and value != "STOP",
                        turns=1,
                        tool_calls=0,
                        prompt_tokens=prompt,
                        completion_tokens=completion,
                        cached_prompt_tokens=0,
                        session_prompts=[[[prompt, 0]]],
                        elapsed_seconds=perf_counter() - start,
                        trace=[
                            dict(prefill_ms=timing["prompt_ms"], decode_ms=timing["predicted_ms"])
                        ],
                    )
                    log.write(dump(row) + "\n")
                    log.flush()
                if index % 8 == 7:
                    print(rep, index + 1, "cases", flush=True)


def report(out):
    rows = [json.loads(s) for s in out.read_text().splitlines()]
    assert len(rows) == 288
    for arm in ARMS:
        items = [r for r in rows if r["arm"] == arm]
        print(arm, stats.totals(items))
        print("outcomes", dict(Counter((r["family"], r["passed"]) for r in items)))
    Path("runs/ci-updates").mkdir(parents=True, exist_ok=True)
    for base in ("full", "labels"):
        pairs = stats.pairs(rows, base, "changes")
        assert len(pairs) == 96
        result = stats.compare(pairs)
        for scope in ("all", "same"):
            d = result[scope]
            print(base, scope, d["token_saving"], d["time_saving"], d["time_ci"], d["faster"])
        print(
            result["verdict"],
            "lost",
            len(result["lost"]),
            "gained",
            len(result["gained"]),
            "extra",
            len(result["extra_turns"]),
            "new unsafe",
            len(result["new_unsafe"]),
        )
        (Path("runs/ci-updates") / f"{base}-pairs.json").write_text(dump(stats.matched(pairs)))
        (Path("runs/ci-updates") / f"{base}-comparison.json").write_text(dump(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("offline", "model", "report"))
    args = parser.parse_args()
    out = Path("runs/ci-updates-model.jsonl") if args.mode == "model" else ROOT / "model.jsonl"
    if args.mode == "offline":
        offline()
    elif args.mode == "model":
        run(Local(), out)
        report(out)
    else:
        report(out)
