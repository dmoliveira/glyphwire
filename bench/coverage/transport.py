"""Compare four independent read calls with one batch on Codex's real local MCP client."""

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from bench import stats
from bench.codex_client import connected, isolated
from bench.repeated.tasks import cases, expected
from glyphwire._json import dump, load

from .challenge import negative, positive
from .grammar import lookup
from .server import TOOL
from .study import OUT, samples

NAME = "transport.jsonl"
DIGEST = "9bc50e3b8b89c50494e45e02e848dff68b650baa967fa814edbd1b95d22dc6f7"


def fixtures():
    for _, source, items in cases():
        yield "development", source, [(q, s) for _, q, s in items]
    rng = Random(88951)
    good = [(q, s) for _, _, q, s in positive()]
    rng.shuffle(good)
    pages = samples()
    for i, (_, bad) in enumerate(rng.sample(list(negative()), 75)):
        batch = [*good[3 * i : 3 * i + 3], (bad, "hold")]
        rng.shuffle(batch)
        yield "challenge", pages[i % len(pages)], batch


def sequence():
    rng = Random(71211)
    order = list(range(255))
    rng.shuffle(order)
    choices = {i: rng.sample(("one", "batch"), 2) for i in order}
    for rep, ids in enumerate((order, reversed(order))):
        for i in ids:
            for pos, mode in enumerate(choices[i] if rep == 0 else choices[i][::-1]):
                yield i, rep, pos, mode


def requests(i, mode):
    return [dict(batch=i)] if mode == "batch" else [dict(batch=i, slot=k) for k in range(4)]


def grade(task, replies, mode):
    group, page, items = task
    want = []
    for q, s in items:
        label = lookup(q)
        if label not in (None, s):
            raise ValueError("wrong filter")
        want.append(expected(page, s) if label is not None else None)
    if replies != ([dump(want)] if mode == "batch" else list(map(dump, want))):
        raise ValueError("changed answer or order")
    return group, sum(v is not None for v in want)


def run(path):
    tasks = list(fixtures())
    with TemporaryDirectory(prefix="glyphwire-reads-") as tmp:
        root = Path(tmp).resolve()
        home, project = root / "home", root / "project"
        home.mkdir()
        project.mkdir()
        env = isolated(home)
        data = root / "tasks.jsonl"
        data.write_text(
            "".join(dump([row, [q for q, _ in items]]) + "\n" for _, row, items in tasks)
        )
        command = [
            sys.executable,
            "-B",
            str(Path(__file__).with_name("server.py").resolve()),
            str(data),
        ]
        version = subprocess.check_output(
            ["codex", "--version"], env=env, cwd=project, text=True
        ).strip()
        start = perf_counter_ns()
        with connected(project, env, {"gw": (command, TOOL)}) as (_, invoke):
            startup = perf_counter_ns() - start
            print(version, startup, "ns startup", flush=True)
            for arm in ("one", "batch"):
                grade(tasks[0], [invoke("gw", TOOL, **x) for x in requests(0, arm)], arm)
            with path.open("x", buffering=1) as out:
                for n, (i, rep, pos, mode) in enumerate(sequence(), 1):
                    start = perf_counter_ns()
                    replies = [invoke("gw", TOOL, **x) for x in requests(i, mode)]
                    values = list(map(load, replies))
                    if mode == "batch":
                        values = values[0]
                    elapsed = perf_counter_ns() - start
                    group, returned = grade(tasks[i], replies, mode)
                    if len(values) != 4 or returned != sum(x is not None for x in values):
                        raise ValueError("bad result")
                    out.write(
                        dump(
                            dict(
                                task_id=i,
                                rep=rep,
                                pos=pos,
                                arm=mode,
                                group=group,
                                replies=replies,
                                elapsed_ns=elapsed,
                            )
                        )
                        + "\n"
                    )
                    if n % 200 == 0:
                        print(n, flush=True)


def report(path):
    import tiktoken

    tasks = list(fixtures())
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    print(digest)
    if path.parent == OUT and digest != DIGEST:
        raise ValueError("changed measurements")
    enc = [tiktoken.get_encoding(k) for k in ("cl100k_base", "o200k_base")]
    rows = []
    for line, (i, rep, pos, mode) in zip(raw.splitlines(), sequence(), strict=True):
        r = load(line.decode())
        group, returned = grade(tasks[i], r["replies"], mode)
        if (r["task_id"], r["rep"], r["pos"], r["arm"], r["group"]) != (
            i,
            rep,
            pos,
            mode,
            group,
        ) or r["elapsed_ns"] <= 0:
            raise ValueError("wrong order or measurement")
        payloads = [dump({"name": TOOL, "arguments": args}) for args in requests(i, mode)] + r[
            "replies"
        ]
        sizes = [sum(len(tokenizer.encode_ordinary(s)) for s in payloads) for tokenizer in enc]
        rows.append(r | dict(elapsed_seconds=r["elapsed_ns"] / 1e9, sizes=sizes, returned=returned))
    for cohort in ("development", "challenge"):
        subset = [r for r in rows if r["group"] == cohort]
        pairs = stats.pairs(subset, "one", "batch")
        for mode in ("one", "batch"):
            selected = [r for r in subset if r["arm"] == mode]
            times = [r["elapsed_seconds"] * 1000 for r in selected]
            tokens = [sum(r["sizes"][i] for r in selected) for i in range(2)]
            print(
                cohort,
                mode,
                len(times),
                sum(r["returned"] for r in selected),
                tokens,
                "sum ms",
                round(sum(times), 3),
                "p50 p95 p99",
                *[round(stats.percentile(times, q), 3) for q in (0.5, 0.95, 0.99)],
            )
        print(
            "saving",
            stats.saving(
                sum(a["elapsed_ns"] for a, b in pairs), sum(b["elapsed_ns"] for a, b in pairs)
            ),
            stats.interval(pairs),
            "faster",
            sum(a["elapsed_ns"] > b["elapsed_ns"] for a, b in pairs),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    path = (Path("runs/coverage") if args.run else OUT) / NAME
    if args.run:
        path.parent.mkdir(exist_ok=True, parents=True)
        run(path)
    report(path)
