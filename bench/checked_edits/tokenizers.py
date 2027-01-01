"""Decompose exact visible prompt savings, once per problem. No provider usage inferred."""

import json
from importlib.metadata import version

from .protocol import ARMS, message
from .trial import references, require


def breakdown(key, ref, encode):
    texts = [message(key, mode, ref) for mode in ARMS]
    system, dev, prompt = zip(*texts, strict=True)
    require(len(set(system)) == 1 and dev[0] == dev[1], "prompt mismatch")
    instruction = [len(encode(x)) for x in dev]
    user = [len(encode(x)) for x in prompt]
    total = [len(encode(system[0])) + a + b for a, b in zip(instruction, user, strict=True)]
    costs = dict(zip(ARMS, total, strict=True))
    removed = dict(
        prose=user[0] - user[1],
        numbering=user[1] - user[2],
        instructions=instruction[1] - instruction[2],
    )
    require(sum(removed.values()) == total[0] - total[2], "accounting")
    return costs | removed


def main():
    import tiktoken

    refs = references()
    out = {"version": version("tiktoken")}
    for enc in ("cl100k_base", "o200k_base"):
        encode = tiktoken.get_encoding(enc).encode_ordinary
        details = {k: breakdown(k, ref, encode) for k, ref in refs.items()}
        totals = {k: sum(v[k] for v in details.values()) for k in next(iter(details.values()))}
        out[enc] = dict(rows=details, totals=totals)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
