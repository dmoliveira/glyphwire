"""Audit host decisions, narrow parser corrections and subsequent message experiments."""

import json
from collections import Counter

from glyphwire._json import load

from ..upstream.patches import identity
from .cases import OUT
from .feedback import FORMATS, plan, selection
from .ledger import jobs, outcome, require, usage
from .normalize import correction
from .report import aggregate, bind, evaluate, summarize, total


def normalize(raw, grades, fixes):
    variants = iter(fixes)
    review = []
    for trial in jobs(raw):
        for r in trial:
            k = r["task"]
            kind, proposal = correction(k, r["reply"])
            if kind is None:
                continue
            a = next(variants, None)
            require(
                a
                and dict(
                    job=r["job"],
                    attempt=r["attempt"],
                    original=identity(r["reply"]),
                    kind=kind,
                    normalized=proposal,
                ).items()
                <= a.items(),
                "correction drift",
            )
            outcome(a["gate"], k, proposal)
            outcome(a["hidden"], k, proposal, True)
            accepted = not a["gate"]["failed"]
            passed = accepted and not a["hidden"]["failed"]
            avoids = accepted and r["attempt"] == 1 and len(trial) == 2
            charge = aggregate([trial[-1]], [grades[(r["job"], len(trial))]])
            review.append(
                dict(
                    job=r["job"],
                    attempt=r["attempt"],
                    task=k,
                    first=r["first"],
                    kind=kind,
                    gate=accepted,
                    passed=passed,
                    actual_job_passed=charge["passed"],
                    avoid_call=avoids,
                    tokens_avoided=charge["tokens"] if avoids else 0,
                )
            )
    require(next(variants, None) is None, "extra correction")
    return review


def feedback(raw, grades, extra, checked):
    selected = list(selection(raw))
    reference = {r["job"]: r for _, r in selected}
    labels = {m: {} for m in FORMATS}
    for (p, _), rec, grade in zip(plan(raw), extra.splitlines(), checked.splitlines(), strict=True):
        r, g = load(rec), load(grade)
        require(
            p.items() <= r.items()
            and dict(job=r["job"], mode=r["mode"], reply_hash=identity(r["reply"])).items()
            <= g.items(),
            "wrong follow-up",
        )
        usage(r)
        outcome(r, r["task"], r["reply"])
        outcome(g, r["task"], r["reply"], True)
        original = reference[p["job"]]
        merged = original | r
        labels[p["mode"]][p["job"]] = aggregate([merged], [g])
    rows = []
    for job, r in reference.items():
        rows.append(
            dict(
                job=job,
                task=r["task"],
                model=r["model"],
                original=aggregate([r], [grades[job, 2]]),
                **{k: v[job] for k, v in labels.items()},
            )
        )
    pairs = [(r["plain"], r["rows"]) for r in rows]
    totals = {k: total([r[k] for r in rows]) for k in ("original", *FORMATS)}
    summary = summarize(pairs)
    return dict(
        totals=totals,
        saved=summary["saved"],
        losses=summary["losses"],
        gains=summary["gains"],
        extra_turns=summary["extra_turns"],
        efficiency=evaluate(pairs) if pairs else None,
        rows=rows,
    )


def audit(raw, hidden, extra, checked, normal):
    decisions, first = bind(raw, hidden)
    grades = {(r["job"], r["attempt"]): r for r in map(load, hidden.splitlines())}
    attempts = [r for j in jobs(raw) for r in j]

    def reason(r):
        if r["check"] == "invalid":
            return r["status"]
        if r["check"] != "evaluated":
            return r["check"]
        if not r["failed"]:
            return "accepted"
        return "example" if 0 in r["failed"] else "control"

    retried = [
        dict(
            job=r["job"],
            task=r["task"],
            model=r["model"],
            first=r["first"],
            reason=reason(r),
            recovered=decisions[r["job"] - 1]["passed"],
        )
        for r in attempts
        if r["attempt"] == 1 and r["failed"]
    ]
    misses = [
        dict(job=r["job"], task=r["task"], first=r["first"], model=r["model"])
        for r in decisions
        if r["escapes"]
    ]
    return dict(
        hashes=[identity(v) for v in (raw, hidden, extra, checked, normal)],
        requests=len(attempts),
        distinct=len({r["patch"] for r in attempts if r["patch"]}),
        reasons=dict(Counter(map(reason, attempts))),
        retried=retried,
        misses=misses,
        same_failures=[r["job"] for r in decisions if r["exhausted"]],
        added_tokens=sum(r["tokens"] - s["tokens"] for r, s in zip(decisions, first, strict=True)),
        normalized=normalize(raw, grades, json.loads(normal)),
        feedback=feedback(raw, grades, extra, checked),
    )


def analyze():
    return audit(
        *[
            (OUT / name).read_text()
            for name in (
                "live.jsonl",
                "grades.jsonl",
                "feedback.jsonl",
                "feedback-grades.jsonl",
                "normalized.json",
            )
        ]
    )


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2))
