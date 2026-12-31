"""Recompute model results and independently replay the literal-path reader."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from time import perf_counter_ns

import tiktoken

from bench.evidence.report import compare, score
from bench.evidence.study import PROMPT, expected
from bench.windows.study import digest
from glyphwire._json import dump, load

from .read import read
from .study import ARMS, MODELS, OUT, fixtures, git, packet, revisions, schedule

SOURCE = "087dffd1438f9dc12c9426c952154d0559f519c38613cb7eef6a64e79f12b93d"
LOCAL_DIGEST = "83011a4aa2e939fa41040162f79df10b5cae7f95a1f8868788baa678ef557fd6"
ARCHIVE = "7ad91147d02ac623561891b34f84b93fc1691290b3aa985510b757445c3037e4"


def local(repo, w, case):
    refs = revisions(w)
    tip = git(repo, "rev-parse", refs[-1])[0].strip()
    base = git(repo, "rev-parse", refs[0] + ("~4" if w % 2 else ""))[0].strip()
    start = perf_counter_ns()
    record, subset = read(repo, case[0], tip, base)
    ns = perf_counter_ns() - start
    if record["answer"] != expected(case):
        raise ValueError("local read differs from Git diffs")
    for arm in ARMS:
        if packet(case, arm) != packet(subset, arm):
            raise ValueError("unexpected presentation")
    return dict(window=w, base=base, tip=tip, ns=ns)


def inputs(repo):
    data = fixtures(repo)
    if digest(data) != SOURCE:
        raise ValueError("changed transfer data")
    return data


def checked_local(repo, data, path, measure):
    fresh = [local(repo, w, c) for w, c in data.items()]
    if measure:
        with path.open("x") as out:
            for row in fresh:
                out.write(dump(row) + "\n")
    if (
        path.resolve() == (OUT / "local.jsonl").resolve()
        and sha256(path.read_bytes()).hexdigest() != LOCAL_DIGEST
    ):
        raise ValueError("changed local observations")
    archive = [load(line) for line in path.read_text().splitlines()]
    for row, new in zip(archive, fresh, strict=True):
        if type(row["ns"]) is not int or row["ns"] <= 0 or row | {"ns": new["ns"]} != new:
            raise ValueError("invalid local record")
    return archive


def summarize(rows):
    return dict(
        n=len(rows),
        exact=sum(r["passed"] for r in rows),
        paths=sum(sum(r["correct"]) for r in rows),
        errors=[[r["task_id"], i] for r in rows for i, ok in enumerate(r["correct"]) if not ok],
        requests=sum(r["turns"] for r in rows),
        calls=sum(r["tool_calls"] for r in rows),
        input=sum(r["prompt_tokens"] for r in rows),
        cached=sum(r["cached_prompt_tokens"] for r in rows),
        output=sum(r["completion_tokens"] for r in rows),
        seconds=round(sum(r["elapsed_seconds"] for r in rows), 6),
    )


def analyze(data, raw, control):
    trials = [load(line.decode()) for line in raw.splitlines()]
    rows = []
    for t, r in zip(schedule(), trials, strict=True):
        if any(r[k] != v for k, v in t.items()) or r["seconds"] <= 0:
            raise ValueError("wrong trial order or timing")
        rows.append(score(r, expected(data[t["task_id"]])))
    models = {}
    for model in MODELS:
        selected = [r for r in rows if r["model"] == model]
        metrics = {}
        for arm in ARMS:
            part = [r for r in selected if r["arm"] == arm]
            metrics[arm] = dict(
                all=summarize(part),
                immediate=summarize([r for r in part if r["task_id"] % 2 == 0]),
                earlier=summarize([r for r in part if r["task_id"] % 2]),
            )
        models[model] = dict(
            metrics=metrics,
            pairs={a + "-" + b: compare(selected, a, b) for a, b in combinations(ARMS, 2)},
        )
    answers = {
        w: dict(paths=c[0], expected=expected(c), variant=packet(c, "adaptive")[0])
        for w, c in data.items()
    }
    enc = tiktoken.get_encoding("o200k_base")
    text = {
        arm: sum(len(enc.encode_ordinary(packet(c, arm)[1])) for c in data.values()) for arm in ARMS
    }
    naive = sum(
        (t[0] if t else 0) != d[0]
        for c in data.values()
        for t, d in zip(
            [[i for i, row in enumerate(c[2], 1) if p in row] for p in c[0]],
            expected(c),
            strict=True,
        )
    )
    report = dict(
        models=models,
        answers=answers,
        variants=Counter(a["variant"] for a in answers.values()),
        tool_tokens=text,
        always_first_touch_errors=naive,
        host=dict(tasks=len(control), ms=sum(r["ns"] for r in control) / 1e6),
    )
    return report, trials


def render(report, trials, data):
    payload = dict(
        models={m: r["metrics"] for m, r in report["models"].items()},
        answers={
            w: a | dict(evidence={arm: packet(data[w], arm)[1] for arm in ARMS})
            for w, a in report["answers"].items()
        },
        prompt=PROMPT,
        trials=trials,
    )
    template = Path(__file__).with_name("explorer.html").read_text()
    return template.replace("__DATA__", dump(payload).replace("<", r"\u003c"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("--directory", type=Path, default=OUT)
    parser.add_argument("--measure-local", action="store_true")
    parser.add_argument("--html", type=Path)
    args = parser.parse_args()
    data = inputs(args.repo)
    control = checked_local(args.repo, data, args.directory / "local.jsonl", args.measure_local)
    if not args.measure_local:
        raw = (args.directory / "trials.jsonl").read_bytes()
        if args.directory.resolve() == OUT.resolve() and sha256(raw).hexdigest() != ARCHIVE:
            raise ValueError("changed observations")
        report, trials = analyze(data, raw, control)
        if args.html:
            args.html.write_text(render(report, trials, data))
        print(json.dumps(report, indent=2))
