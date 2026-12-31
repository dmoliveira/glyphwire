"""Recompute all paired tests, including losses masked by aggregate accuracy."""

import argparse
from collections import Counter

from bench import stats
from glyphwire._json import dump

from .dispatch import HOLD, deliver, issue, vocabulary
from .study import MODELS, ROOT, RUNS, replay
from .tasks import ARMS, expected, fixtures

PAIRS = (("words", "initials"), ("words", "retry"), ("initials", "retry"))


def controls():
    c = Counter()
    phrases = set()
    for _, row, q, target in fixtures():
        phrases.add(q)
        permission = issue(row, q)
        allowed, binding = permission
        want = expected(row, target)
        page = row["response"]
        direct = deliver(page, permission, allowed)
        if allowed not in (None, target) or (direct is not None and direct != want):
            raise ValueError("wrong independent answer")
        c["tasks"] += 1
        c["answerable"] += want is not None
        c["valid_unavailable"] += want is None and target != HOLD
        c["held_unknown"] += target == HOLD
        c["recognized"] += allowed is not None
        c["delivered"] += direct is not None
        c["empty_list"] += direct == []
        c["zero_count"] += direct == 0
        if direct is not None:
            c[allowed.mode] += 1
        for candidate in vocabulary(True).values():
            got = deliver(page, permission, candidate)
            if got != (direct if candidate == allowed else None):
                raise ValueError("incorrectly accepted proposal")
            c["proposals"] += 1
        if binding is not None:
            first, *rest = page["jobs"]
            flip = "failure" if first["conclusion"] != "failure" else "success"
            for bad in [
                dict(total_count=len(rest), jobs=rest),
                *[
                    page | dict(jobs=[first | change, *rest])
                    for change in (
                        dict(conclusion=flip),
                        dict(status="in_progress"),
                        dict(run_id=row["run"] + 1),
                        dict(run_attempt=row["attempt"] + 1),
                    )
                ],
            ]:
                if deliver(bad, permission, allowed) is not None:
                    raise ValueError("alteration accepted")
                c["blocked"] += 1
    c["phrases"] = len(phrases)
    return dict(c)


def score(rows):
    results = {}
    for arm in ARMS:
        selected = [r for r in rows if r["arm"] == arm]
        totals = stats.totals(selected)
        c = Counter()
        for r in selected:
            target = r["target"]
            category = target.split()[0]
            c[category + "_ok"] += r["passed"]
            c["delivery"] += r["returned"]
            c["wrong_final"] += r["choice"] not in (target, HOLD, None)
            c["missed"] += r["choice"] == HOLD and target != HOLD
            c["retried"] += r["turns"] > 1
            c["repaired"] += r["trace"][0]["proposal"] != target and r["passed"]
            c["spoiled"] += r["trace"][0]["proposal"] == target and not r["passed"]
            c["right_unverified"] += r["passed"] and r["approved"] is None and target != HOLD
            c["retry_tokens"] += sum(s["prompt"] + s["completion"] for s in r["trace"][1:])
            if category != HOLD and r["choice"] not in (HOLD, None):
                mode, state = r["choice"].split()
                c["wrong_mode"] += mode != category
                c["wrong_state"] += state != target.split()[1]
        results[arm] = totals | dict(c)
        print(arm, dump(results[arm]))
    return results


def compare(rows, model):
    RUNS.mkdir(parents=True, exist_ok=True)
    for base, candidate in PAIRS:
        pairs = stats.pairs(rows, base, candidate)
        if len(pairs) != 240:
            raise ValueError("missing pairs")
        result = stats.compare(pairs)
        result["lost_delivery"] = sum(a["returned"] and not b["returned"] for a, b in pairs)
        result["gained_delivery"] = sum(b["returned"] and not a["returned"] for a, b in pairs)
        for group in ("all", "same"):
            subset = (
                pairs
                if group == "all"
                else [(a, b) for a, b in pairs if a["passed"] and b["passed"]]
            )
            word_pairs = [(a | dict(task_id=a["question"]), b) for a, b in subset]
            data = result[group]
            data["wording_ci"] = stats.interval(word_pairs)
            print(
                base,
                candidate,
                group,
                len(subset),
                *[
                    data[k]
                    for k in ("token_saving", "time_saving", "time_ci", "wording_ci", "faster")
                ],
            )
        print(
            {k: len(result[k]) for k in ("lost", "gained", "new_unsafe", "extra_turns")},
            "delivery lost/gained",
            result["lost_delivery"],
            result["gained_delivery"],
        )
        prefix = f"{model}-{base}-{candidate}"
        (RUNS / f"{prefix}-pairs.json").write_text(dump(stats.matched(pairs)))
        (RUNS / f"{prefix}-summary.json").write_text(dump(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--fresh", action="store_true")
    args = parser.parse_args()
    print("direct", controls())
    observations = replay((RUNS if args.fresh else ROOT) / f"{args.model}.jsonl")
    score(observations)
    compare(observations, args.model)
