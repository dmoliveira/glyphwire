"""Deterministic transport checks. No model inference and no network access."""

import json
from collections import Counter
from itertools import product
from random import Random

from glyphwire._json import dump, load

from .data import MENU, archives
from .study import BOOK
from .wire import KINDS, Catalog, Receiver, Ticket, exchange, frame, pack, supply


def blocked(receiver, action):
    state = vars(receiver).copy()
    try:
        action()
    except ValueError:
        if vars(receiver) != state:
            raise ValueError("rejection changed receiver state") from None
        return
    raise ValueError("unexpected acceptance")


def exercise(page):
    """Use a correct envelope where possible so checks go beyond checksums."""
    n = len(page.labels)
    t = Ticket(page.stream, 2, page.index, n)
    r = Receiver(t.stream, t.revision, t.sequence)
    good = pack(t, page.labels, "M", BOOK)
    altered = Catalog((MENU[::-1],))
    key = BOOK.identity
    header = load(good)
    bad = header[:-1] + [(header[-1] + 1) % 2**32]
    wrong_revision = Ticket(t.stream, 1, t.sequence, n)
    wrong_stream = Ticket(t.stream + 1, 2, t.sequence, n)
    future = Ticket(t.stream, 2, t.sequence + 1, n)

    def fetch(request):
        return supply(t, BOOK, request)

    cases = {
        "old_revision": pack(wrong_revision, page.labels, "M", BOOK),
        "other_stream": pack(wrong_stream, page.labels, "M", BOOK),
        "future": pack(future, page.labels, "M", BOOK),
        "truncated": good[:-1],
        "damage": dump(bad),
        "version": dump([0, *header[1:]]),
        "bad_mode": frame(t, "Z", 0, []),
        "bad_length": frame(t, "L", 0, [*page.labels, "success"]),
        "bad_groups": frame(t, "G", 0, {"failure": [1, 1]}),
        "bad_default": frame(t, "X", 0, [n + 1, "success", {}]),
        "bad_palette": frame(t, "P", 0, [["success", "success"], "0"]),
        "bad_digit": frame(t, "F", key, "9" * max(n, 1)),
        "range": frame(t, "M", key, str(4**n)),
        "leading_zero": frame(t, "M", key, "00"),
    }
    for message in cases.values():
        blocked(r, lambda msg=message: r.receive(msg, n, fetch))
    blocked(r, lambda: r.receive(good, n))
    blocked(r, lambda: r.receive(good, n + 1, fetch))
    blocked(r, lambda: r.receive(good, n, lambda _: frame(wrong_revision, "V", key, BOOK.menus)))
    blocked(r, lambda: r.receive(good, n, lambda _: frame(t, "V", key, altered.menus)))
    blocked(r, lambda: r.receive(good, n, lambda _: frame(t, "V", altered.identity, altered.menus)))
    cold = exchange(r, t, page.labels, "M", BOOK)[1]
    blocked(r, lambda: r.receive(good, n, fetch))
    changed = pack(future, page.labels, "M", altered)
    blocked(r, lambda: r.receive(changed, n))
    warm = exchange(r, future, page.labels, "F", BOOK)[1]
    r.evict()
    third = Ticket(t.stream, 2, t.sequence + 2, n)
    recovered = exchange(r, third, page.labels, "M", BOOK)[1]
    r.revise(3)
    fourth = Ticket(t.stream, 3, t.sequence + 3, n)
    stale = pack(Ticket(t.stream, 2, t.sequence + 3, n), page.labels, "M", BOOK)
    blocked(r, lambda: r.receive(stale, n, fetch))
    revised = exchange(r, fourth, page.labels, "M", altered)[1]
    if list(map(len, (cold, warm, recovered, revised))) != [3, 1, 3, 3]:
        raise ValueError("synchronization count")
    return (
        *cases,
        "no_fetch",
        "inventory",
        "stale_reply",
        "menu_order",
        "wrong_reply_id",
        "duplicate",
        "revision_reuse",
        "after_update",
    )


def audit():
    rejected = Counter()
    recovered = 0
    semantic_controls = 0
    for pages in archives().values():
        for page in pages:
            rejected.update(exercise(page))
            recovered += 1
            if page.labels:
                # A trusted sender can still label a job incorrectly. Measure this separately.
                other = ("failure" if page.labels[0] == "success" else "success", *page.labels[1:])
                r = Receiver(1, 1)
                t = Ticket(1, 1, 0, len(other))
                delivered, _ = exchange(r, t, other, "M", BOOK)
                semantic_controls += delivered != page.labels
    sizes = [(2,) * 8, (2, 3, 4, 5), (1, 2, 1, 2), (4, 3, 2), (12, 2)]
    exhaustive = 0
    for i, shape in enumerate(sizes):
        book = Catalog(tuple(tuple(str(j) for j in range(size)) for size in shape))
        t = Ticket(i, 1, 0, len(shape))
        for vector in product(*book.menus):
            for k in KINDS:
                exchange(Receiver(i, 1), t, vector, k, book)
            exhaustive += 1
    rng = Random(104729)
    random_cases = 512
    for i in range(random_cases):
        alphabet = tuple(
            [
                "✓",
                "é",
                "e\u0301",
                'a"b',
                "α",
                "\\",
                "line\nbreak",
                "null",
                "0",
                "🧪",
                " ",
                *map(str, range(1, 54)),
            ]
        )
        size = rng.choice([0, 1, 3, 12, 64, 128, 256])
        options = tuple(rng.sample(alphabet, rng.choice((1, 2, 3, 10, 11, 64))))
        values = tuple(rng.choices(options, k=size))
        for k in KINDS:
            exchange(Receiver(i, 2), Ticket(i, 2, 0, size), values, k, Catalog((options,)))
    return dict(
        rejections=dict(rejected),
        blocked=sum(rejected.values()),
        pages=recovered,
        successful_transfers=recovered * 4,
        wrong_source_preserved=semantic_controls,
        shapes=sizes,
        exhaustive=exhaustive,
        seed=104729,
        random=random_cases,
        round_trips=(exhaustive + random_cases) * len(KINDS),
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
