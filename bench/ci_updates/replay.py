"""Verify recorded outcomes, compare direct reads, and recompute the paired summaries."""

import hashlib
import json
from collections import Counter
from pathlib import Path
from random import Random

from . import choose, study

ROOT = Path("results/ci-updates")


def check_observations(module, name, fixtures, expected, seed):
    raw = (ROOT / name).read_bytes()
    digests = {
        "model.jsonl": "9a88e2b259f2d0c3bd6e35a3ea1ac0c602a057180fcaa957381bc0aeb7d7f8b7",
        "choose.jsonl": "e8be58f0b64421ad154c03ad436fd99aa21813cab8fc9678f1cfc2e5535f4b02",
    }
    if hashlib.sha256(raw).hexdigest() != digests[name]:
        raise ValueError(f"archive changed: {name}")
    rows = [json.loads(s) for s in raw.splitlines()]
    rng = Random(seed)
    rng.shuffle(fixtures)
    order = {item[0]: rng.sample(module.ARMS, len(module.ARMS)) for item in fixtures}
    keys = []
    for rep, seq in enumerate((fixtures, reversed(fixtures))):
        for item in seq:
            arms = order[item[0]]
            for pos, arm in enumerate(arms if not rep else reversed(arms)):
                keys.append((item[0], rep, pos, arm))
    assert len(keys) == len(rows)
    for row, key in zip(rows, keys, strict=True):
        assert tuple(row[k] for k in ("task_id", "rep", "pos", "arm")) == key
        assert row["expected"] == expected[key[0]]
        assert row["turns"] == 1 and row["cached_prompt_tokens"] == 0
        assert row["completion_tokens"] > 0 and row["elapsed_seconds"] > 0
        assert row["session_prompts"] == [[[row["prompt_tokens"], 0]]]
        if module is choose:
            choices = choose.CODES if row["arm"] == "codes" else choose.WORDS
            parsed = next((key for key, value in choices.items() if value == row["value"]), None)
            assert parsed == row["parsed"]
            assert not row["accepted"] or parsed in ("hold", row["expected"])
            assert row["passed"] == (row["accepted"] and parsed == row["expected"])
        else:
            assert row["passed"] == (row["expected"] == row["value"])
    print(name, "verified", len(rows))
    return rows


def direct(pages):
    counts = {suite: choose.summary(suite, page, ids, build) for suite, page, ids, build in pages}
    failed = [suite for suite, count in counts.items() if count]
    return failed[0] if len(failed) == 1 else "hold"


def main():
    observations = list(study.cases())
    check_observations(
        study,
        "model.jsonl",
        observations,
        {key: target for key, _, _, target in observations},
        38519,
    )
    fixtures = list(choose.fixtures())
    rows = check_observations(
        choose, "choose.jsonl", fixtures, {key: target for key, _, target in fixtures}, 77541
    )
    for _key, pages, target in fixtures:
        assert direct(pages) == target
    for arm in choose.ARMS:
        selected = [row for row in rows if row["arm"] == arm]
        counts = Counter((r["expected"], r["parsed"]) for r in selected)
        print(arm, "expected and proposed", dict(counts))
    print("Direct check", len(fixtures), "of", len(fixtures))
    study.report(ROOT / "model.jsonl")
    choose.report(ROOT / "choose.jsonl")


if __name__ == "__main__":
    main()
