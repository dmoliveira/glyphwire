"""Counterfactual only. Remove calls with verified direct answers, retaining other traces."""

from pathlib import Path

from glyphwire._json import dump
from scripts.evaluate_efficiency import compare_results

from ..repeated.compiled import classify
from ..repeated.study import HASHES, ROOT, replay
from ..repeated.tasks import cases
from .grammar import lookup, route


def metrics(key, steps, correct):
    return dict(
        task_id=key,
        turns=len(steps),
        passed=correct,
        prompt_tokens=sum(s["prompt"] for s in steps),
        completion_tokens=sum(s["completion"] for s in steps),
        cached_prompt_tokens=0,
        session_prompts=[[[s["prompt"], 0]] for s in steps],
    )


def pairs(rows):
    index = {key: (row, items) for key, row, items in cases()}
    data = {"baseline": [], "candidate": []}
    for r in rows:
        if r["arm"] != "single":
            continue
        key = f"{r['task_id']}/{r['rep']}"
        source, items = index[r["task_id"]]
        qs = tuple(q for _, q, _ in items)
        if any(lookup(q) != classify(q) for q in qs):
            raise ValueError("eligibility differs on archived set")
        bound = route(source, qs)
        results = bound.verify(bound.vector, qs, source["response"])
        retained = []
        correct = True
        for answer, step, choice, target, state in zip(
            results, r["trace"], r["choices"], r["targets"], bound.states, strict=True
        ):
            if answer is None:
                retained.append(step)
                correct &= choice == target
            elif state != target:
                raise ValueError("wrong replacement")
        data["baseline"].append(metrics(key, r["trace"], r["passed"]))
        data["candidate"].append(metrics(key, retained, correct))
    return data


if __name__ == "__main__":
    out = Path("runs/coverage")
    out.mkdir(parents=True, exist_ok=True)
    for model in HASHES:
        data = pairs(replay(ROOT / f"{model}.jsonl"))
        report = compare_results(data, compact=True)
        print(model, report["baseline"], report["candidate"], report["flags"])
        (out / f"{model}-pairs.json").write_text(dump(data))
