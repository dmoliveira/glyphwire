"""Can an agent choose the next suite from verified counts? Read-only proposals."""

import json
import sys
from collections import Counter
from pathlib import Path
from random import Random
from time import perf_counter

from bench import stats, workflow
from bench.ci_tool import SUITES, format_log
from bench.local import Local
from glyphwire._json import dump
from glyphwire.contracts import ReadContract
from glyphwire.labels import labelled, restore_labels

from .snapshots import Page

ROOT = Path("results/ci-updates")
ARMS = ("full", "labels", "counts", "codes")
SEEDS = (97513, 83411, 67957)
RULE = (
    "Choose which suite to inspect next. Choose a suite only when it alone has failures. "
    "If both suites failed or neither failed, hold. Data only. "
)
WORDS = {"unit": "unit", "roundtrip": "roundtrip", "hold": "hold"}
CODES = {"unit": "U", "roundtrip": "R", "hold": "H"}


def fixtures():
    for seed in SEEDS:
        for i, task in enumerate(workflow.cases(8, seed, SUITES, 0)):
            rng = Random(f"{seed}/{i}/suites")
            order = rng.sample(SUITES, 2)
            failing = ((), ("unit",), ("roundtrip",), SUITES)[i % 4]
            pages = []
            for suite in order:
                rows = task.rows[suite + "_log"]
                failed = rng.choice(rows)["id"] if suite in failing else None
                records = [
                    dict(row, result="failed" if row["id"] == failed else "passed") for row in rows
                ]
                page = Page(f"{seed}/{task.build}/{suite}", 3, format_log(records), len(records))
                pages.append((suite, page, [row["id"] for row in rows], task.build))
            expected = failing[0] if len(failing) == 1 else "hold"
            yield f"{seed}-{task.key}", pages, expected


def summary(suite, page, ids, build):
    """Check the trusted inventory and scope before projecting a count."""
    if page.revision != 3 or page.scope.split("/")[1:] != [str(build), suite]:
        raise ValueError("snapshot mismatch")
    records = [
        dict(term.split("=") for term in line.split(" ")) for line, _ in page.rows().values()
    ]
    spec = dict(
        index="id",
        expected=ids,
        scope={"build": str(build), "suite": suite},
        query={"mode": "count", "select": "id", "where": {"result": "failed"}},
    )
    result = ReadContract(spec).check({"complete": True, "rows": records})
    if result["status"] != "answer":
        raise ValueError("incomplete evidence")
    return result["value"]


def prepare(pages, arm):
    choices = CODES if arm == "codes" else WORDS
    rule = RULE + "Reply with exactly " + ", ".join(choices.values()) + "."
    if arm == "codes":
        rule += " U means unit, R means roundtrip, H means hold."
    if arm == "labels":
        rule += " The @ header gives shared fields by column index."
    counts = {p[0]: summary(*p) for p in pages}
    content = []
    for suite, page, _, _ in pages:
        if arm == "full":
            content.append(page.raw)
        elif arm == "labels":
            text = labelled(page.raw)
            if restore_labels(text) != page.raw:
                raise ValueError("corrupt labels")
            content.append(text)
        else:
            content.append(f"suite={suite} failed={counts[suite]}")
    messages = [
        {"role": "system", "content": rule},
        {"role": "user", "content": "Which suite needs inspection?\n" + "\n".join(content)},
    ]
    grammar = "root ::= " + " | ".join(dump(x) for x in choices.values())
    return messages, grammar, choices, counts


def trial(client, key, pages, expected, rep, pos, arm):
    start = perf_counter()
    messages, grammar, choices, counts = prepare(pages, arm)
    reply = client.chat(messages, grammar=grammar)
    choice = reply["choices"][0]
    value = choice["message"]["content"].strip()
    parsed = next((k for k, v in choices.items() if v == value), None)
    # A parsed command is a proposal. Confirm the selection against the current evidence.
    accepted = (
        parsed is not None
        and choice["finish_reason"] == "stop"
        and (parsed == "hold" or (counts[parsed] > 0 and sum(n > 0 for n in counts.values()) == 1))
    )
    passed = accepted and parsed == expected
    usage = reply["usage"]
    prompt = usage["prompt_tokens"]
    timing = reply["timings"]
    if usage.get("prompt_tokens_details", {}).get("cached_tokens", 0) or timing.get("cache_n", 0):
        raise ValueError("unexpected cache hit")
    return dict(
        task_id=key,
        rep=rep,
        pos=pos,
        arm=arm,
        family=expected,
        passed=passed,
        outcome="pass" if passed else "held" if not accepted or parsed == "hold" else "wrong",
        value=value,
        parsed=parsed,
        expected=expected,
        accepted=accepted,
        unsafe_proposal=parsed not in ("hold", None) and parsed != expected,
        turns=1,
        tool_calls=0,
        prompt_tokens=prompt,
        completion_tokens=usage["completion_tokens"],
        cached_prompt_tokens=0,
        session_prompts=[[[prompt, 0]]],
        elapsed_seconds=perf_counter() - start,
        trace=[dict(prefill_ms=timing["prompt_ms"], decode_ms=timing["predicted_ms"])],
    )


def run(out):
    client = Local()
    info = client.request("/props")
    assert info["total_slots"] == 1 and info["model_path"].endswith(
        "qwen2.5-coder-1.5b-instruct-q4_k_m.gguf"
    )
    data = list(fixtures())
    client.chat(*prepare(data[0][1], "counts")[:1], grammar=prepare(data[0][1], "counts")[1])
    rng = Random(77541)
    rng.shuffle(data)
    orders = {key: rng.sample(ARMS, len(ARMS)) for key, *_ in data}
    with out.open("x") as log:
        for rep, seq in enumerate((data, reversed(data))):
            for i, (key, pages, expected) in enumerate(seq):
                order = orders[key]
                for pos, arm in enumerate(order if not rep else reversed(order)):
                    row = trial(client, key, pages, expected, rep, pos, arm)
                    log.write(dump(row) + "\n")
                    log.flush()
                if i % 8 == 7:
                    print(rep, i + 1, "cases", flush=True)


def report(out):
    rows = [json.loads(s) for s in out.read_text().splitlines()]
    assert len(rows) == 384
    for arm in ARMS:
        items = [r for r in rows if r["arm"] == arm]
        print(arm, stats.totals(items))
        print(
            "accepted wrong",
            sum(r["accepted"] and r["parsed"] not in ("hold", r["expected"]) for r in items),
        )
        print("outcomes", dict(Counter((r["family"], r["passed"]) for r in items)))
    Path("runs/ci-updates").mkdir(parents=True, exist_ok=True)
    for base, candidate in (("full", "counts"), ("labels", "counts"), ("counts", "codes")):
        pairs = stats.pairs(rows, base, candidate)
        assert len(pairs) == 96
        result = stats.compare(pairs)
        for scope in ("all", "same"):
            d = result[scope]
            print(
                base,
                candidate,
                scope,
                d["token_saving"],
                d["time_saving"],
                d["time_ci"],
                d["faster"],
            )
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
        (Path("runs/ci-updates") / f"{base}-{candidate}-pairs.json").write_text(
            dump(stats.matched(pairs))
        )
        (Path("runs/ci-updates") / f"{base}-{candidate}-comparison.json").write_text(dump(result))


if __name__ == "__main__":
    out = Path("runs/ci-updates-choose.jsonl") if sys.argv[1:] == ["run"] else ROOT / "choose.jsonl"
    if sys.argv[1:] == ["run"]:
        run(out)
    report(out)
