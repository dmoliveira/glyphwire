"""Counterfactual final-message costs on identical already-checked edits."""

import json
import sys

from .grade import scored
from .index import OUT
from .study import ARMS, parse, require


def analyze(root):
    import tiktoken

    data = list(scored(root))
    result = {"version": tiktoken.__version__}
    for name in ("o200k_base", "cl100k_base"):
        codec = tiktoken.get_encoding(name)
        answers = {}
        for arm in ARMS:
            selected = [
                r for r in data if r["arm"] == arm and r["status"] in ("accepted", "reserved")
            ]
            echoes = []
            for r in selected:
                event = [e for e in r["trace"] if "grade" in e][-1]
                text = event["args"]["edits"] if arm == "receipt" else r["reply"]
                require(parse(r["task"], text)["patch"] == event["grade"]["patch"], "edit changed")
                echoes.append(len(codec.encode_ordinary(text)))
            ok = len(codec.encode_ordinary("OK")) * len(selected)
            answers[arm] = dict(
                n=len(selected), echo=sum(echoes), receipt=ok, difference=sum(echoes) - ok
            )
        result[name] = answers
    return result


if __name__ == "__main__":
    path = OUT / "wire.json"
    data = analyze(OUT)
    if "--check" in sys.argv:
        require(json.loads(path.read_text()) == data, "tokenizer drift")
    else:
        path.write_text(json.dumps(data, indent=2) + "\n")
