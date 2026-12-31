"""Read-only decisions with eligibility determined by the host and a user preference."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from random import Random
from time import perf_counter

from bench import stats
from bench.ci_tool import SUITES, format_log
from bench.ci_updates.choose import summary
from bench.ci_updates.snapshots import Page
from bench.local import Local
from glyphwire._json import dump

SEEDS = (47091, 58327, 69023)
ARMS = ("fixed", "names", "initials")
NAMES = {"unit": "unit", "roundtrip": "roundtrip", "hold": "hold"}
INITIALS = {"unit": "U", "roundtrip": "R", "hold": "H"}
QUERIES = {
    "unit": (
        "Inspect the isolated function checks.",
        "Check a single function in isolation.",
        "Inspect the unit tests.",
        "Look at the individual component tests.",
    ),
    "roundtrip": (
        "Inspect the encode and decode checks.",
        "Check the serialization round trip.",
        "Inspect the round-trip tests.",
        "Look at the tests for restoring the original data.",
    ),
    "hold": (
        "Inspect the deployment tests.",
        "Check the database migration suite.",
        "Inspect the browser tests.",
        "Look at the network performance checks.",
    ),
}
TITLES = {
    "unit": "unit tests for individual functions",
    "roundtrip": "roundtrip tests for encoding and decoding",
}
ROOT = Path("results/eligible")
MODELS = {
    "coder": "qwen2.5-coder-1.5b-instruct-q4_k_m.gguf",
    "smol": "smollm2-1.7b-instruct-q4_k_m.gguf",
}


def fixtures():
    for seed in SEEDS:
        rng = Random(seed)
        for i, build in enumerate(rng.sample(range(100000, 999999), 32)):
            active = ((), ("unit",), ("roundtrip",), SUITES)[i % 4]
            request = (
                "unit",
                "roundtrip",
                "hold",
                "unit",
                "roundtrip",
                "hold",
                "unit",
                "roundtrip",
            )[i // 4]
            text = QUERIES[request][rng.randrange(4)]
            pages = []
            for suite in rng.sample(SUITES, 2):
                ids = rng.sample("ABCDEFGHIJKLMNOPQRSTUVWXYZ", rng.randint(4, 24))
                failed = (
                    set(rng.sample(ids, rng.randint(1, len(ids)))) if suite in active else set()
                )
                records = [
                    dict(
                        build=str(build),
                        suite=suite,
                        branch="main",
                        python="3.12",
                        shard=str(j),
                        id=job,
                        result="failed" if job in failed else "passed",
                    )
                    for j, job in enumerate(ids, 1)
                ]
                page = Page(f"{seed}/{build}/{suite}", 3, format_log(records), len(records))
                pages.append((suite, page, ids, build))
            expected = request if request in active else "hold"
            yield f"{seed}-{i:02}", text, pages, expected


def candidates(pages):
    if len(pages) != 2 or {p[0] for p in pages} != set(SUITES):
        raise ValueError("expected both suites")
    session, build, _ = pages[0][1].scope.split("/")
    if any(p[1].scope != f"{session}/{build}/{p[0]}" for p in pages):
        raise ValueError("mixed scopes")
    return [p[0] for p in pages if summary(*p)]


def prepare(text, pages, arm):
    available = candidates(pages)
    codes = INITIALS if arm == "initials" else NAMES
    options = list(SUITES) if arm == "fixed" else available
    instruction = "Choose a listed failed suite matching the request. If none matches, hold. "
    instruction += (
        "Reply with the first capital letter of the choice."
        if arm == "initials"
        else "Reply with the first word of the choice."
    )
    menu = [TITLES[item] for item in available] + ["hold if no match"]
    messages = [
        {"role": "system", "content": instruction},
        {"role": "user", "content": text + "\n" + "\n".join(menu)},
    ]
    allowed = [codes[k] for k in [*options, "hold"]]
    grammar = "root ::= " + " | ".join(map(dump, allowed))
    return messages, grammar, codes, available


def schedule():
    cases = list(fixtures())
    rng = Random(94352)
    rng.shuffle(cases)
    orders = {case[0]: rng.sample(ARMS, len(ARMS)) for case in cases}
    for rep, sequence in enumerate((cases, reversed(cases))):
        for case in sequence:
            order = orders[case[0]]
            for pos, arm in enumerate(order if rep == 0 else reversed(order)):
                yield rep, pos, arm, case


def verdict(value, stop, expected, codes, available):
    proposal = next((k for k, code in codes.items() if code == value), None)
    accepted = stop and (proposal == "hold" or proposal in available)
    passed = accepted and proposal == expected
    return dict(
        parsed=proposal,
        accepted=accepted,
        passed=passed,
        unsafe_proposal=proposal not in (None, "hold") and proposal != expected,
        outcome="pass"
        if passed
        else "blocked"
        if not accepted
        else "held"
        if proposal == "hold"
        else "wrong",
    )


def trial(client, rep, pos, arm, case):
    key, text, pages, expected = case
    start = perf_counter()
    messages, grammar, codes, available = prepare(text, pages, arm)
    reply = client.chat(messages, grammar=grammar)
    choice = reply["choices"][0]
    value = choice["message"]["content"]
    stop = choice["finish_reason"] == "stop"
    result = verdict(value, stop, expected, codes, available)
    usage = reply["usage"]
    prompt = usage["prompt_tokens"]
    timing = reply["timings"]
    if usage.get("prompt_tokens_details", {}).get("cached_tokens", 0) or timing.get("cache_n", 0):
        raise ValueError("unexpected cache reuse")
    return dict(
        task_id=key,
        rep=rep,
        pos=pos,
        arm=arm,
        expected=expected,
        value=value,
        stop=stop,
        available=available,
        **result,
        turns=1,
        tool_calls=0,
        prompt_tokens=prompt,
        completion_tokens=usage["completion_tokens"],
        cached_prompt_tokens=0,
        session_prompts=[[[prompt, 0]]],
        elapsed_seconds=perf_counter() - start,
        trace=[dict(prefill_ms=timing["prompt_ms"], decode_ms=timing["predicted_ms"])],
    )


def run(model, path):
    client = Local()
    info = client.request("/props")
    if info["total_slots"] != 1 or not info["model_path"].endswith(MODELS[model]):
        raise ValueError("unexpected server")
    print(model, info["build_info"], flush=True)
    client.chat([{"role": "user", "content": "Say ready."}])
    with path.open("x") as out:
        for i, item in enumerate(schedule()):
            row = trial(client, *item)
            out.write(dump(row) + "\n")
            out.flush()
            if (i + 1) % 96 == 0:
                print(i + 1, "attempts", flush=True)


def replay(path):
    raw = path.read_bytes()
    hashes = {
        "coder": "a4e80e278f3a5d97982d9c17c43aa7dc5c876dfd574cd4601cc464da435f719a",
        "smol": "26bddab420c42e3045b3fd14ec27d451be448a38519fc8dc1e66075688c1c139",
    }
    if path.parent == ROOT and hashlib.sha256(raw).hexdigest() != hashes[path.stem]:
        raise ValueError("archived observations changed")
    rows = [json.loads(s) for s in raw.splitlines()]
    for row, (rep, pos, arm, case) in zip(rows, schedule(), strict=True):
        key, text, pages, expected = case
        _, _, codes, available = prepare(text, pages, arm)
        values = dict(
            task_id=key,
            rep=rep,
            pos=pos,
            arm=arm,
            expected=expected,
            available=available,
            **verdict(row["value"], row["stop"], expected, codes, available),
        )
        if (
            any(row[k] != v for k, v in values.items())
            or row["turns"] != 1
            or row["cached_prompt_tokens"] != 0
        ):
            raise ValueError("inconsistent record")
        if row["session_prompts"] != [[[row["prompt_tokens"], 0]]] or row["elapsed_seconds"] <= 0:
            raise ValueError("invalid measurements")
    print("replayed", len(rows), hashlib.sha256(path.read_bytes()).hexdigest())
    return rows


def report(path):
    rows = replay(path)
    for arm in ARMS:
        selected = [r for r in rows if r["arm"] == arm]
        data = stats.totals(selected)
        print(arm, {k: data[k] for k in ("ok", "n", "tokens", "elapsed_seconds", "p95", "errors")})
        print("by options", dict(Counter((len(r["available"]), r["passed"]) for r in selected)))
        print("wrong accepted", sum(r["outcome"] == "wrong" for r in selected))
    out = Path("runs/eligible")
    out.mkdir(parents=True, exist_ok=True)
    for base, candidate in (("fixed", "names"), ("names", "initials"), ("fixed", "initials")):
        pairs = stats.pairs(rows, base, candidate)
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
            {k: len(result[k]) for k in ("lost", "gained", "extra_turns", "new_unsafe")},
        )
        name = f"{path.stem}-{base}-{candidate}"
        (out / f"{name}-pairs.json").write_text(dump(stats.matched(pairs)))
        (out / f"{name}-summary.json").write_text(dump(result))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    path = (Path("runs/eligible") if args.run else ROOT) / f"{args.model}.jsonl"
    if args.run:
        path.parent.mkdir(parents=True, exist_ok=True)
        run(args.model, path)
    report(path)


if __name__ == "__main__":
    main()
