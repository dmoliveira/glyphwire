"""Alternative model outputs on group-invariant questions with host-owned expansion."""

import sys
from collections import Counter
from itertools import permutations
from pathlib import Path
from time import perf_counter

from glyphwire._json import dump, load

from .data import archives
from .report import decode
from .study import MODELS, REVIEW, SYSTEM, connected
from .wire import Receiver, Ticket, exchange, groups

ARMS = ("rows", "words", "letters")
ORDER = tuple(permutations(ARMS))
DEV = "Call review exactly once. Return only the requested answer."
# Each predicate sees the outcome, size of its group and the complete histogram.
RULES = {
    "largest": (
        "Select all jobs in the most frequent conclusion, including all ties.",
        lambda s, n, c: n == max(c.values()),
    ),
    "smallest": (
        "Select all jobs in the least frequent observed conclusion, including all ties.",
        lambda s, n, c: n == min(c.values()),
    ),
    "repeat": ("Select every job whose conclusion occurs at least twice.", lambda s, n, c: n >= 2),
    "minority": (
        "Select all jobs where fewer than half the jobs have that same conclusion.",
        lambda s, n, c: 2 * n < c.total(),
    ),
    "other": (
        "Select jobs that neither succeeded nor were skipped.",
        lambda s, n, c: s not in ("success", "skipped"),
    ),
    "single": ("Select jobs whose conclusion occurs exactly once.", lambda s, n, c: n == 1),
    "two": ("Select all jobs with a conclusion occurring exactly twice.", lambda s, n, c: n == 2),
    "nonfailure": ("Select every job except failures.", lambda s, n, c: s != "failure"),
    "nonmajor": (
        "Select jobs with a non-success conclusion shared by at least two jobs.",
        lambda s, n, c: s != "success" and n >= 2,
    ),
}
TARGETS = (
    (1, 54, "largest"),
    (3, 13, "minority"),
    (2, 25, "single"),
    (3, 33, "smallest"),
    (1, 55, "nonfailure"),
    (3, 18, "other"),
    (1, 1, "two"),
    (2, 27, "repeat"),
    (1, 59, "two"),
    (3, 16, "nonmajor"),
    (1, 36, "smallest"),
    (2, 1, "largest"),
)
INSTRUCTION = {
    "rows": "Return a JSON array of the selected row numbers in ascending order, or [] for none.",
    "words": "Return a JSON array of the selected conclusion names, or [] for none.",
    "letters": "Return the selected letters concatenated without spaces, or - for none.",
}


def cases():
    return [(archives()[a][b], rule) for a, b, rule in TARGETS]


def schedule():
    for i, (page, rule) in enumerate(cases()):
        for m in MODELS[:: 1 if i % 2 == 0 else -1]:
            for arm in ORDER[(i + 3 * MODELS.index(m)) % 6]:
                yield dict(model=m, arm=arm, task=page.key, target=rule), page


def oracle(page, rule):
    predicate = RULES[rule][1]
    histogram = Counter(page.labels)
    return [i for i, s in enumerate(page.labels, 1) if predicate(s, histogram[s], histogram)]


def prompt(rule, arm):
    return RULES[rule][0] + " " + INSTRUCTION[arm]


def table(labels, arm):
    members = groups(labels)
    if len(members) > 26:
        raise ValueError("too many groups")
    fields = {
        "rows": "Groups [conclusion,count,rows]",
        "words": "Groups [conclusion,count]",
        "letters": "Groups [letter,conclusion,count]",
    }
    data = []
    for i, (s, ids) in enumerate(members.items()):
        entry = [s, len(ids)]
        if arm == "letters":
            entry.insert(0, chr(65 + i))
        if arm == "rows":
            entry.append(ids)
        data.append(entry)
    return fields[arm] + "\n" + dump(data)


def provide(page, arm):
    t = Ticket(page.stream, 1, page.index, len(page.labels))
    labels, frames = exchange(Receiver(t.stream, t.revision, t.sequence), t, page.labels, "P")
    return table(labels, arm), frames


def resolve(page, arm, reply):
    if arm == "rows":
        return decode(reply, len(page.ids))
    if arm not in ("letters", "words") or type(reply) is not str:
        return None
    mapping = groups(page.labels)
    if arm == "letters":
        mapping = {chr(65 + i): v for i, v in enumerate(mapping.values())}
        text = reply.strip(" \t\r\n")
        if not text:
            return None
        selected = [] if text == "-" else list(text)
    else:
        try:
            selected = load(reply)
        except (TypeError, ValueError):
            return None
    if (
        type(selected) is not list
        or any(type(s) is not str or s not in mapping for s in selected)
        or len(selected) != len(set(selected))
    ):
        return None
    return sorted(i for s in selected for i in mapping[s])


def fingerprint(page, rule, arm, text, frames):
    from hashlib import sha256

    return sha256(
        dump(
            [SYSTEM, DEV, REVIEW, prompt(rule, arm), page.run, page.ids, arm, text, frames]
        ).encode()
    ).hexdigest()


def run(client, p, page):
    trace = []

    def respond(name, args):
        start = perf_counter()
        text, frames = provide(page, p["arm"])
        trace.append(
            dict(
                seconds=perf_counter() - start,
                frames=len(frames),
                hash=fingerprint(page, p["target"], p["arm"], text, frames),
            )
        )
        return text

    start = perf_counter()
    result = client.session(
        p["model"], prompt(p["target"], p["arm"]), [REVIEW], SYSTEM, DEV, respond, max_calls=3
    )
    answer = resolve(page, p["arm"], result["reply"])
    return dict(**p, **result, elapsed=perf_counter() - start, trace=trace, answer=answer)


def main(path):
    plans = list(schedule())
    done = [load(line) for line in path.read_text().splitlines()] if path.exists() else []
    if len(done) > len(plans) or any(
        not p.items() <= r.items() for (p, _), r in zip(plans, done, strict=False)
    ):
        raise ValueError("schedule drift")
    with connected() as client, path.open("a") as out:
        for i, (p, page) in enumerate(plans[len(done) :], len(done) + 1):
            row = run(client, p, page)
            print(dump(row), file=out, flush=True)
            print(i, p, row["calls"], len(row["steps"]), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
