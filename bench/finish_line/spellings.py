"""Post-hoc finite spellings, evaluated offline only. No general-purpose literal parser."""

import json
import re
from functools import lru_cache
from itertools import permutations, product

from glyphwire._json import dump, load

from .cases import TASKS, source
from .study import OUT, Workspace


def forms(edits):
    text = dump(edits)
    # Identifiers and operators are fixed host constants, never arbitrary values.
    yield text
    yield text.replace('"', "'")
    yield re.sub(r'\["([a-z_]+)",', r"[\1,", text)


@lru_cache(maxsize=8)
def dictionary(task):
    choices = {}
    for names in permutations(TASKS[task]):
        for ops in product(*(source(n).choices for n in names)):
            edits = [[k, *v] for k, v in zip(names, ops, strict=True)]
            for word in forms(edits):
                if word in choices:
                    raise ValueError("ambiguous vocabulary")
                choices[word] = dump(edits)
    return choices


def recognize(task, raw):
    if type(raw) is not str or len(raw) > 2048 or not raw.isascii():
        return None
    try:
        # Preserve existing strict JSON semantics, including escaped underscores.
        key = dump(load(raw))
    except ValueError:
        # Outside JSON, tolerate horizontal space only after a delimiter or
        # surrounding the array. Match a complete, already generated word.
        key = re.sub(r",[ \t]+", ",", raw.strip(" \t"))
    return dictionary(task).get(key)


def review():
    results = []
    accepted = unchanged = 0
    for file in ("trials", "repeat"):
        for row in map(load, (OUT / (file + ".jsonl")).read_text().splitlines()):
            for i, s in enumerate(row["sessions"]):
                is_final = row["arm"] in ("both", "final")
                raw = (
                    s["reply"]
                    if is_final
                    else next(
                        (a["args"]["edits"] for a in s["trace"] if a["tool"] == "submit"), None
                    )
                )
                normalized = recognize(row["task"], raw)
                if normalized is None:
                    raise ValueError("unrecognized recorded form")
                accepted += 1
                if s["grade"]["status"] != "invalid":
                    if dump(load(raw)) != normalized:
                        raise ValueError("meaning changed")
                    unchanged += 1
                    continue
                ws = Workspace(dict(arm="both"), TASKS[row["task"]])
                for call in s["trace"]:
                    if call["tool"] == "read":
                        ws.call("read", call["args"])
                grade = ws.grade(normalized)
                # No inferred dollars or seconds. The original model already
                # received FAIL on this request, and might behave differently.
                later = row["sessions"][i + 1 :]
                results.append(
                    dict(
                        file=file,
                        task=row["task"],
                        arm=row["arm"],
                        model=row["model"],
                        raw=raw,
                        canonical=normalized,
                        grade=grade,
                        later_requests=sum(len(z["steps"]) for z in later),
                        later_tokens=sum(
                            z["output"] + sum(t for t, _ in z["steps"]) for z in later
                        ),
                    )
                )
    words = 0
    for task in TASKS:
        for w, text in dictionary(task).items():
            if recognize(task, w) != text or recognize(task, w.replace(",", ", ")) != text:
                raise ValueError("word drift")
            words += 1
    return dict(spellings=words, observations=accepted, unchanged=unchanged, recovered=results)


if __name__ == "__main__":
    print(json.dumps(review(), indent=2))
