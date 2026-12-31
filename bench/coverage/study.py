"""Score frozen questions and independently check the job IDs and holds."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from random import Random
from time import perf_counter_ns

from bench import stats
from bench.intent_source import labels, read_archive
from bench.repeated.compiled import classify
from bench.repeated.tasks import ROOT, cases, expected
from bench.repeated.transfer import DIGEST, NAME, groups
from glyphwire._json import dump

from .challenge import negative, normalized, positive, previous
from .grammar import TABLE, lookup, route

OUT = Path("results/coverage")
SEEDS = (44213, 44837, 45971)
MEMORY = {normalized(q): s for q, s in previous() if s != "hold" and classify(q) == s}
METHODS = {"literal": lambda q: MEMORY.get(normalized(q)), "prior": classify, "compiled": lookup}


def questions():
    strata = {}
    rows = []
    for group, fid, q, state in positive():
        result = {name: fn(q) for name, fn in METHODS.items()}
        if any(value not in (None, state) for value in result.values()):
            raise ValueError("wrong state")
        if result["prior"] and not result["compiled"]:
            raise ValueError("lost request")
        counts = strata.setdefault(group, Counter())
        counts["total"] += 1
        for method, s in result.items():
            counts[method] += s == state
        rows.append(dict(group=group, frame=fid, question=q, state=state, **result))
    malformed = Counter()
    for kind, q in negative():
        if lookup(q) is not None or classify(q) is not None:
            raise ValueError("unsupported request recognized")
        malformed[kind] += 1
    return dict(positive=strata, negative=malformed, table_size=len(TABLE)), rows


def foreign(data):
    totals = {}
    for part in ("train", "test", "ubuntu", "stackoverflow"):
        text = [q for q, _ in labels(data, part)]
        totals[part] = dict(
            n=len(text), unique=len(set(text)), recognized=sum(lookup(q) is not None for q in text)
        )
        if totals[part]["recognized"]:
            raise ValueError("review unexpected request match")
    return totals


def samples():
    raw = (ROOT / NAME).read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("wrong workflow data")
    return [json.loads(line) for line in raw.splitlines()]


def workloads():
    records = []
    for _, row, items in cases():
        records.append(row)
        yield "development", row, [(q, s) for _, q, s in items]
    for row in samples():
        records.append(row)
        for group in groups(row):
            yield "former_transfer", row, [(q, s) for s, q in group]
    if len({r["run"] for r in records}) != 210:
        raise ValueError("expected 210 distinct workflows")
    for seed in SEEDS:
        rng = Random(seed)
        order = records.copy()
        rng.shuffle(order)
        pos = [(q, s) for _, _, q, s in positive()]
        rng.shuffle(pos)
        bad = rng.sample(list(negative()), len(pos))
        for i, (item, (_, other)) in enumerate(zip(pos, bad, strict=True)):
            queries = [item, (other, "hold")]
            rng.shuffle(queries)
            yield "challenge", order[i % len(order)], queries


def reject(bound, qs, page):
    try:
        bound.verify(bound.vector, qs, page)
    except ValueError:
        return
    raise ValueError("released a modified page")


def deliver():
    totals = {}
    for group, row, items in workloads():
        counts = totals.setdefault(group, Counter())
        qs = tuple(q for q, _ in items)
        page = row["response"]
        previous_ok = set()
        for name, fn in (("prior", classify), ("compiled", lookup)):
            bound = route(row, qs, fn)
            result = bound.verify(bound.vector, qs, page)
            if bound.verify(bound.vector, qs, page | {"jobs": page["jobs"][::-1]}) != result:
                raise ValueError("order changed result")
            for i, ((_, target), state, answer) in enumerate(
                zip(items, bound.states, result, strict=True)
            ):
                want = expected(row, target)
                if (
                    state not in (None, target)
                    or (state is None) != (answer is None)
                    or (answer is not None and answer != want)
                ):
                    raise ValueError("wrong state or list")
                if name == "prior":
                    counts["eligible"] += want is not None
                    counts["unavailable"] += want is None and target != "hold"
                    counts["negative"] += target == "hold"
                    if answer is not None:
                        previous_ok.add(i)
                elif i in previous_ok and answer is None:
                    raise ValueError("lost a previous answer")
                counts[name] += answer is not None
                counts[name + "_empty"] += answer == []
            if name == "compiled" and any(state is not None for state in bound.states):
                first, *rest = page["jobs"]
                flip = "failure" if first["conclusion"] != "failure" else "success"
                for change in (
                    dict(conclusion=flip),
                    dict(run_id=row["run"] + 1),
                    dict(run_attempt=row["attempt"] + 1),
                    dict(status="in_progress"),
                ):
                    reject(bound, qs, page | dict(jobs=[first | change, *rest]))
                reject(bound, qs, dict(total_count=len(rest), jobs=rest))
                counts["blocked"] += 5
    return totals


def archive_usage():
    from bench.repeated.study import HASHES, replay

    index = {key: (row, items) for key, row, items in cases()}
    summaries = {}
    for model in HASHES:
        counts = Counter()
        for r in replay(ROOT / f"{model}.jsonl"):
            if r["arm"] != "single":
                continue
            row, items = index[r["task_id"]]
            qs = tuple(q for _, q, _ in items)
            bound = route(row, qs)
            results = bound.verify(bound.vector, qs, row["response"])
            for answer, step, (_, _, target) in zip(results, r["trace"], items, strict=True):
                if answer is not None and answer != expected(row, target):
                    raise ValueError("wrong replacement")
                counts["all"] += 1
                counts["tokens"] += step["prompt"] + step["completion"]
                if answer is not None:
                    counts["saved_calls"] += 1
                    counts["saved_input"] += step["prompt"]
                    counts["saved_output"] += step["completion"]
        summaries[model] = counts
    return summaries


def time_routes():
    tasks = list(positive())
    rng = Random(46957)
    rng.shuffle(tasks)
    records = []
    for group, fid, q, state in tasks:
        order = rng.sample(["prior", "compiled"], 2)
        if classify(q) not in (None, state) or lookup(q) not in (None, state):
            raise ValueError("misclassification")
        for rep, methods in enumerate((order, order[::-1])):
            for name in methods:
                fn = METHODS[name]
                start = perf_counter_ns()
                for _ in range(100):
                    fn(q)
                elapsed = perf_counter_ns() - start
                records.append(
                    dict(
                        group=group,
                        task_id=f"{group}-{fid}",
                        state=state,
                        rep=rep,
                        method=name,
                        elapsed_ns=elapsed,
                    )
                )
    return records


def describe(rows):
    for group in ("adjective", "relative", "free"):
        for name in ("prior", "compiled"):
            times = [
                r["elapsed_ns"] / 100000
                for r in rows
                if r["group"] == group and r["method"] == name
            ]
            if len(times) != 150 or min(times) <= 0:
                raise ValueError("bad timing")
            print(
                group,
                name,
                "microseconds per classification, p50 p95 p99",
                *[round(stats.percentile(times, p), 3) for p in (0.5, 0.95, 0.99)],
            )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    data, rows = questions()
    data["delivery"] = deliver()
    data["usage"] = archive_usage()
    if args.fetch or args.archive:
        data["outside"] = foreign(read_archive(args.archive))
    elif args.record:
        parser.error("recording requires --archive or --fetch")
    else:
        print("External wording control skipped. Use --archive or --fetch to check it.")
    files = {"questions.jsonl": "".join(dump(r) + "\n" for r in rows)}
    clock = OUT / "timing.jsonl"
    if args.record:
        files["timing.jsonl"] = "".join(dump(r) + "\n" for r in time_routes())
        data["timing_sha256"] = hashlib.sha256(files["timing.jsonl"].encode()).hexdigest()
        files["results.json"] = json.dumps(data, indent=2, sort_keys=True) + "\n"
        for name, content in files.items():
            with (OUT / name).open("x") as out:
                out.write(content)
    data["timing_sha256"] = hashlib.sha256(clock.read_bytes()).hexdigest()
    saved = json.loads((OUT / "results.json").read_bytes())
    if "outside" not in data:
        saved.pop("outside")
    if saved != data or files["questions.jsonl"] != (OUT / "questions.jsonl").read_text():
        raise ValueError("changed results")
    print(json.dumps(data))
    describe([json.loads(s) for s in clock.read_bytes().splitlines()])


if __name__ == "__main__":
    main()
