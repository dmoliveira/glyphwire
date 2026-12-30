"""Check counts, one ID and explicit lists on the separately selected workflow attempts."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire._json import dump
from glyphwire.job_page import answer, make_binding
from glyphwire.read_server import bound_read

from .actions_report import CASES, DENY, ROOT, compatible, validate
from .actions_sample import LIST_PROJECTS, PROJECTS, SETS, TRANSFER_PROJECTS
from .binding_actions import check_cli
from .job_sets import QUESTIONS

MODES = ("count", "one", "list")
NEGATIVES = (
    *DENY,
    "Which jobs failed? Retry them.",
    "Which jobs failed yesterday?",
    "Which jobs were not canceled?",
    "Which job IDs passed or failed?",
)
RAW = ROOT / "list-attempts.jsonl"
REPORT = ROOT / "list-holdout.json"


def expected(page, state, mode, usable):
    if not usable:
        return None, "unavailable"
    ids = sorted(row["id"] for row in page["jobs"] if row["conclusion"] == state)
    if mode == "one":
        if not ids:
            return {"status": "missing"}, "missing"
        if len(ids) > 1:
            return None, "ambiguous"
        return {"status": "answer", "value": ids[0]}, "id"
    if mode == "count":
        return {"status": "answer", "value": len(ids)}, "positive" if ids else "zero"
    if mode != "list":
        raise ValueError("unknown response type")
    kind = "multiple" if len(ids) > 1 else "single" if ids else "empty"
    return {"status": "answer", "value": ids}, kind


def tampered(page, binding, alternatives):
    first, *rest = page["jobs"]
    other = "success" if first["conclusion"] == "failure" else "failure"
    yield {"total_count": len(rest), "jobs": rest}, binding
    yield page | {"jobs": [first | {"conclusion": other}, *rest]}, binding
    yield page | {"jobs": [first | {"run_attempt": first["run_attempt"] + 1}, *rest]}, binding
    for q in alternatives:
        if q != binding["question"]:
            yield page, binding | {"question": q}


def issue(*args):
    try:
        return make_binding(*args)
    except ValueError:
        return None


def score(row, cli, path, seen):
    repo, run, attempt, page = (row[k] for k in ("repo", "run", "attempt", "response"))
    usable = compatible(run, attempt, page)
    counts = Counter(attempts=1, jobs=len(page["jobs"]), incomplete=int(not usable))
    decisions = []
    for state, pair in CASES.items():
        questions = (*pair, QUESTIONS[state])
        for mode, text in zip(MODES, questions, strict=True):
            want, kind = expected(page, state, mode, usable)
            args = run, attempt, page, text
            got, reference = answer(*args), issue(*args)
            decisions.append((text, got))
            held = got["status"] == "defer"
            counts["n"] += 1
            counts[mode + "_" + kind] += 1
            counts[mode + "_held"] += held
            counts["held"] += held
            if want is None:
                counts["wrong"] += not held
                counts["unexpected_binding"] += reference is not None
            else:
                counts["eligible"] += 1
                ok = dump(got) == dump(want)
                counts["correct"] += ok
                counts[mode + "_correct"] += ok
                counts["avoidable"] += held
                counts["wrong"] += not ok and not held
                if reference is not None:
                    flipped = page | {"jobs": page["jobs"][::-1]}
                    counts["verified"] += all(
                        dump(bound_read(data, reference)) == dump(want) for data in (page, flipped)
                    )
                    for data, request in tampered(page, reference, questions):
                        counts["blocked"] += bound_read(data, request)["status"] == "defer"
            key = (repo, mode, kind)
            if key not in seen:
                if cli:
                    check_cli(cli, path, *args, got, reference)
                seen.add(key)
    for q in NEGATIVES:
        args = run, attempt, page, q
        counts["unsupported"] += 1
        counts["declined"] += answer(*args)["status"] == "defer" and issue(*args) is None
    return counts, decisions


def evaluate(raw, cli=None):
    rows = [json.loads(line) for line in raw.splitlines()]
    validate(rows, LIST_PROJECTS)
    previous = {
        json.loads(s)["run"]
        for name in ("attempts.jsonl", "transfer-attempts.jsonl")
        for s in (ROOT / name).read_bytes().splitlines()
    }
    if (
        set(LIST_PROJECTS) & {*PROJECTS, *TRANSFER_PROJECTS}
        or previous.intersection(row["run"] for row in rows)
        or {row["repo"] for row in rows} != set(LIST_PROJECTS)
    ):
        raise ValueError("missing project or shared selection")
    seen = set()
    decisions = []
    projects = defaultdict(Counter)
    groups = Counter()
    total = Counter()
    with TemporaryDirectory(prefix="glyphwire unseen ") as root:
        for row in rows:
            data, outcome = score(row, cli, Path(root, "original question.json"), seen)
            projects[row["repo"]].update(data)
            groups[row["repo"], row["group"]] += 1
            total.update(data)
            decisions.append([row["run"], row["attempt"], outcome])
    eligible = total["eligible"]
    passes = (
        total["wrong"] == total["avoidable"] == total["unexpected_binding"] == 0
        and total["correct"] == total["verified"] == eligible
        and total["correct"] + total["held"] == total["n"] == len(rows) * 15
        and total["blocked"] == eligible * 5
        and total["declined"] == total["unsupported"] == len(rows) * len(NEGATIVES)
        and total["list_correct"] * 10 >= 9 * len(rows) * 5
        and total["list_multiple"] > 0
    )
    return {
        "source": hashlib.sha256(raw).hexdigest(),
        "decisions": hashlib.sha256(dump(decisions).encode()).hexdigest(),
        "selection": {r: {g: groups[r, g] for g in SETS} for r in LIST_PROJECTS},
        "projects": projects,
        "all": total,
        "passes": passes,
        "representatives": len(seen),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument(
        "--replay",
        action="store_true",
        help="require an exact archive match, including any missed target",
    )
    p.add_argument(
        "--cli", type=Path, help="also check one installed example per result type per project"
    )
    args = p.parse_args()
    data = evaluate(RAW.read_bytes(), args.cli.resolve(strict=True) if args.cli else None)
    encoded = json.dumps(data, sort_keys=True, indent=2) + "\n"
    if args.write:
        REPORT.write_text(encoded, encoding="utf-8")
    elif encoded != REPORT.read_text(encoding="utf-8"):
        raise ValueError("list holdout changed")
    print("holdout", data["selection"], dict(data["all"]), data["passes"])
    if args.cli:
        print("installed cases", data["representatives"])
    if not data["passes"]:
        if args.replay:
            print("exact replay of a missed target")
        else:
            raise SystemExit("list evaluation missed its target")


if __name__ == "__main__":
    main()
