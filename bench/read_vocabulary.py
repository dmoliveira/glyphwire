"""Test exact phrase reuse on new controlled CI requests, near misses and unfamiliar wording."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from glyphwire import PhraseBook, ReadMenu
from glyphwire._json import dump

from .read_aliases import aliases, registered, signature
from .read_audit import describe, observe, upper
from .read_challenge import challenges
from .read_report import label, no_bounds
from .read_run import frame_code
from .read_tasks import anchor, examples, oracle
from .read_transfer import SEEDS, corpus

FORMS = (
    ("I need the job that ", "."),
    ("Find the job that ", "."),
    ("Identify the job that ", "."),
    ("Give the ID of the job that ", "."),
    ("Please tell me which job ", "."),
    ("Which job ", "?"),
    ("Name the job that ", "."),
)
OUT = Path("results/reads/vocabulary.json")
FAMILY_ALPHA = 0.05 / 4


def compile_book(labeled):
    # Each frame is an explicit host rule. The job descriptions come only from training.
    labels = defaultdict(set)
    for t in labeled:
        sentence = signature(t)
        if not sentence:
            continue
        pairs = [(a, b) for a, b in FORMS if sentence.startswith(a) and sentence.endswith(b)]
        if len(pairs) != 1:
            raise ValueError("unregistered calibration form")
        prefix, suffix = pairs[0]
        phrase = sentence[len(prefix) : -len(suffix)]
        labels[phrase].add(t.key)
    entries = {
        prefix + s + suffix: sorted(keys)
        for s, keys in sorted(labels.items())
        for prefix, suffix in FORMS
    }
    return entries, {s: sorted(keys) for s, keys in sorted(labels.items())}


def resolve(book, t, menu):
    # Match the body literally. The prefix and a single explicit exclusion are checked
    # separately, exactly as in the unfactored alias control.
    body = signature(t)
    keys = book.keys_for(body)
    if not keys or not registered({body: keys}, t):
        return menu.resolve([])
    return book.resolve(menu, body)


def limits(c):
    if not c["released"] or not c["answerable"]:
        return {"passed": False}
    cap = upper(c["wrong"], c["released"], FAMILY_ALPHA)
    floor = 1 - upper(c["answerable"] - c["correct"], c["answerable"], FAMILY_ALPHA)
    return {
        "risk_upper_pct": round(100 * cap, 6),
        "useful_lower_pct": round(100 * floor, 6),
        "passed": cap <= 0.0025 and floor >= 0.75,
    }


def assess(tasks, book, whole, score_limits=False):
    counts = defaultdict(Counter)
    by_kind = defaultdict(lambda: defaultdict(Counter))
    digest = hashlib.sha256()
    for t, expected, kind in tasks:
        menu = ReadMenu(t.snapshot())
        outcomes = {
            "anchor": frame_code(menu.resolve([anchor(t.question)])),
            "whole": frame_code(menu.resolve(registered(whole, t))),
            "book": frame_code(resolve(book, t, menu)),
        }
        digest.update(
            dump([t.name, t.question, t.rows, t.complete, kind, expected, outcomes]).encode()
            + b"\n"
        )
        for k, value in outcomes.items():
            observe(counts[k], label(expected), label(value))
            observe(by_kind[kind][k], label(expected), label(value))
    result = dict(
        sha256=digest.hexdigest(),
        methods={k: no_bounds(describe(v)) for k, v in counts.items()},
        groups={
            k: {name: no_bounds(describe(v)) for name, v in stats.items()}
            for k, stats in sorted(by_kind.items())
        },
    )
    if score_limits:
        result["book_bounds"] = limits(counts["book"])
    return result


def run():
    train = list(examples(True))
    whole = aliases(train)
    entries, vocab = compile_book(train)
    book = PhraseBook(entries)
    result = {
        "training": len(train),
        "unique_bodies": len(whole),
        "entries": len(entries),
        "labels": vocab,
    }
    for group in SEEDS:
        result[group] = assess(corpus(group), book, whole, True)
    result["challenge"] = assess(((t, oracle(t), t.scenario) for t in challenges()), book, whole)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    result = run()
    if args.write:
        OUT.write_text(json.dumps(result, indent=2) + "\n")
    if result != json.loads(OUT.read_text()):
        raise ValueError("vocabulary results changed")
    for group in (*SEEDS, "challenge"):
        print(group, result[group].get("book_bounds"))
        for method, r in result[group]["methods"].items():
            print(method, r["answerable"], r["correct"], r["wrong"], r["deferred"], r["useful_pct"])


if __name__ == "__main__":
    main()
