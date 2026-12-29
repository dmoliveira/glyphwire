"""Check the bounded matcher against explicit small language expansion."""

import random
from collections import Counter, defaultdict
from itertools import product

from glyphwire import ReadGrammar

VOCAB = ("a", "b", "a b", "a a", "b a", "b b", "b a b", "a b a")


def enumerate_outputs(spec):
    possible = defaultdict(list)
    for rule in spec["rules"]:
        for combo in product(*(spec["terms"][name] for name in rule["match"])):
            possible[" ".join(combo)].append(rule["keys"])
    return possible


def agreement(size=128):
    counts = Counter()
    for i in range(size):
        rng = random.Random(f"joint-grammar/1/{i}")
        terms = {k: rng.sample(VOCAB, rng.randint(2, 4)) for k in ("x", "y", "z")}
        rules = [
            {
                "match": rng.choices(list(terms), k=rng.randint(1, 4)),
                "keys": rng.choice([[], ["red"], ["green"], ["blue"], ["green", "red"]]),
            }
            for _ in range(6)
        ]
        spec = dict(terms=terms, rules=rules)
        expected = enumerate_outputs(spec)
        grammar = ReadGrammar(spec)
        # Enumerate all binary strings through depth 7 and all longer valid forms.
        cases = set(expected)
        for length in range(1, 8):
            cases.update(" ".join(s) for s in product("ab", repeat=length))
        for text in sorted(cases):
            outputs = expected.get(text, [])
            union = {k for group in outputs for k in group}
            blocked = [] in outputs
            wanted = () if blocked else tuple(sorted(union))
            if grammar.keys_for(text) != wanted:
                raise ValueError(f"disagreement in grammar {i} on {text}")
            counts["questions"] += 1
            counts["matching"] += bool(outputs)
            counts["multiple_parses"] += len(outputs) > 1
            counts["block_overrides"] += blocked and bool(union)
            counts["multiple_keys"] += len(wanted) > 1
    return {"grammars": size, **counts}


if __name__ == "__main__":
    print(agreement())
