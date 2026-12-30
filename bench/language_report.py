"""Reproduce paired routing decisions and the independent finite grammar check."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from glyphwire import PhraseBook, ReadMenu
from glyphwire._json import dump
from glyphwire.history import CIHistory, interpretations

from .grammar_oracle import agreement
from .language_cases import stress
from .read_aliases import aliases, registered
from .read_audit import observe
from .read_challenge import challenges
from .read_report import label
from .read_tasks import examples, oracle
from .read_transfer import corpus
from .read_vocabulary import compile_book, resolve

OUT = Path("results/accuracy/language.json")
POLICIES = ("whole", "book", "grammar", "book_only", "grammar_only")


def delivery(t):
    return {"rows": t.rows, "complete": t.complete}


def judge(cases, whole, book, states=None):
    summary = defaultdict(Counter)
    parts = defaultdict(lambda: defaultdict(Counter))
    digest = hashlib.sha256()
    losses = Counter()
    gains = Counter()
    misses = []
    prior = None
    for t, expected, kind, source in cases:
        if source is not prior:
            build = source.rows[0]["build"]
            policy = CIHistory(build, [r["id"] for r in source.rows])
            receipt = policy.receipt(delivery(source)) if source.complete else None
            prior = source
        guarded = policy.checked_menu(delivery(t), receipt)
        menu = ReadMenu(t.snapshot()) if guarded is None else guarded
        matches = interpretations(t.question, build, vocabulary="reviewed")
        old = resolve(book, t, menu)
        new = menu.resolve(matches)
        results = {
            "whole": guarded.resolve(registered(whole, t)) if guarded else None,
            "book": old if guarded else None,
            "grammar": new if guarded else None,
            "book_only": old,
            "grammar_only": new,
        }
        target = label(expected)
        if states is not None:
            default = guarded.resolve(interpretations(t.question, build)) if guarded else None
            observe(states, target, default if default and default["status"] != "defer" else None)
        for k, r in results.items():
            if r and r["status"] == "defer":
                results[k] = None
            observe(summary[k], target, results[k])
            observe(parts[kind][k], target, results[k])
        if target is not None:
            for k in ("whole", "book", "book_only"):
                losses[k] += results[k] == target and results["grammar"] != target
                gains[k] += results[k] != target and results["grammar"] == target
        if results["grammar"] is not None and results["grammar"] != target:
            misses.append([t.name, kind])
        digest.update(
            (
                dump([t.name, t.question, t.complete, t.rows, kind, expected, results]) + "\n"
            ).encode()
        )
    return {
        "sha256": digest.hexdigest(),
        "methods": summary,
        "kinds": parts,
        "lost": losses,
        "gained": gains,
        "wrong_answers": misses,
        "passes": not misses and not any(losses.values()),
    }


def samples(cases):
    for t in cases:
        yield t, oracle(t), t.scenario, t


def assess():
    train = list(examples(True))
    whole = aliases(train)
    book = PhraseBook(compile_book(train)[0])
    suites = {
        "training": samples(train),
        "early": samples(examples()),
        "challenge": samples(challenges()),
        **{k: ((t, g, why, t) for t, g, why in corpus(k)) for k in ("familiar", "shift")},
        "stress": stress(),
    }
    states = defaultdict(Counter)
    data = {name: judge(cases, whole, book, states[name]) for name, cases in suites.items()}
    passed = all(d["passes"] for d in data.values()) and data["stress"]["gained"]["book"] > 0
    if any(x["wrong"] for x in states.values()):
        raise ValueError("a status-only read was incorrect")
    return {"groups": data, "oracle": agreement(), "passes": passed, "states": states}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    data = assess()
    if args.write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    elif data != json.loads(OUT.read_text()):
        raise ValueError("language report mismatch")
    for k, v in data["groups"].items():
        methods = v["methods"]
        print(
            k,
            methods["book"]["n"],
            methods["book"]["answerable"],
            {name: (s["correct"], s["wrong"]) for name, s in methods.items()},
            "lost",
            dict(v["lost"]),
            flush=True,
        )
    if not data["passes"]:
        raise SystemExit("controlled grammar missed release threshold")
    print("verified", data["oracle"])


if __name__ == "__main__":
    main()
