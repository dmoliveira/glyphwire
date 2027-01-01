"""Frozen transfer check on independently collected public snapshots."""

import json
import sys
from collections import Counter
from functools import cache
from hashlib import sha256
from pathlib import Path

from glyphwire._json import load

from .collect import LIMITS, PROJECTS
from .data import OUT, Page
from .study import MODELS, main, render
from .study import fingerprint as fingerprint
from .sweep import choose, measure, totals
from .wire import Receiver, Ticket, exchange

ARMS = ("pairs", "selected")


def validate(item):
    jobs = item["jobs"]
    if item["total"] != len(jobs) or len(jobs) > 100:
        return "incomplete"
    if len(set(j[0] for j in jobs)) != len(jobs):
        return "duplicate"
    for jid, run, attempt, status, state in jobs:
        if type(jid) is not int or jid <= 0 or (run, attempt) != (item["run"], item["attempt"]):
            return "identity"
        if status != "completed" or type(state) is not str or not state:
            return "unknown"
    return None


@cache
def pages():
    raw = (OUT / "fresh.jsonl").read_bytes()
    if sha256(raw).hexdigest() != (OUT / "fresh.sha256").read_text().strip():
        raise ValueError("source drift")
    result = []
    held = []
    jobs = set()
    runs = set()
    expected = Counter({(p, g): n for p in PROJECTS for g, n in LIMITS.items()})
    seen = Counter()
    for i, line in enumerate(raw.decode().splitlines()):
        r = load(line)
        seen[r["repo"], r["group"]] += 1
        if r["run"] in runs:
            raise ValueError("duplicate run")
        runs.add(r["run"])
        problem = validate(r)
        if problem:
            held.append(dict(run=r["run"], reason=problem))
            continue
        ids = tuple(j[0] for j in r["jobs"])
        if jobs.intersection(ids):
            raise ValueError("overlapping snapshots")
        jobs.update(ids)
        page = Page(4, i, r["repo"], r["run"], ids, tuple(j[4] for j in r["jobs"]))
        result.append((page, r["group"]))
    if seen != expected:
        raise ValueError("missing stratum")
    return result, held


def cases():
    chosen = {}
    for p, g in pages()[0]:
        if not p.labels or (p.repo, g) in chosen:
            continue
        target = "failure" if g == "push" else Counter(p.labels).most_common(1)[0][0]
        chosen[p.repo, g] = (p, target)
    return list(chosen.values())


def oracle(page, target):
    return page.answer(target)


def select(labels):
    return "default" if max(Counter(labels).values(), default=0) >= 9 else "groups"


def send(page, kind):
    ticket = Ticket(page.stream, 1, page.index, len(page.ids))
    return exchange(Receiver(page.stream, 1, page.index), ticket, page.labels, kind)


def provide(page, arm):
    if arm not in ARMS:
        raise ValueError("arm")
    labels, frames = send(page, "L" if len(page.labels) <= 2 else "P")
    return render(labels, select(labels) if arm == "selected" else "pairs"), frames


def schedule():
    for i, (page, target) in enumerate(cases()):
        for model in MODELS[:: 1 if i % 2 == 0 else -1]:
            for arm in ARMS[:: 1 if (i + MODELS.index(model)) % 2 == 0 else -1]:
                yield dict(task=page.key, model=model, arm=arm, target=target), page


def offline():
    items, held = pages()
    records = []
    for page, group in items:
        chosen = select(page.labels)
        views = {a: measure([render(page.labels, a)]) for a in ("pairs", "groups", "default")}
        views["selected"] = views[chosen]
        t = Ticket(page.stream, 1, page.index, len(page.labels))
        wire = {k: measure(send(page, k)[1]) for k in ("L", "G", "X", "P")}
        wire["auto"] = wire[choose(t, page.labels)]
        wire["selected"] = wire["L" if len(page.labels) <= 2 else "P"]
        records.append(
            dict(
                page=page.key,
                repo=page.repo,
                group=group,
                jobs=len(page.labels),
                layout=chosen,
                views=views,
                wire=wire,
            )
        )

    def summary(rs):
        return dict(
            count=len(rs),
            jobs=sum(r["jobs"] for r in rs),
            empty=sum(not r["jobs"] for r in rs),
            selected=Counter(r["layout"] for r in rs),
            **{
                name: {key: totals([r[name][key] for r in rs]) for key in records[0][name]}
                for name in ("views", "wire")
            },
        )

    return dict(
        totals=summary(records),
        held=held,
        projects={p: summary([r for r in records if r["repo"] == p]) for p in PROJECTS},
        records=records,
    )


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(json.dumps(offline(), indent=2))
    else:
        main(Path(sys.argv[1]), schedule, provide)
