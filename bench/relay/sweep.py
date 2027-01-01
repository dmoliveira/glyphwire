"""Count the actual application frames. Price each direction as its own message."""

import json
from collections import Counter
from functools import cache
from hashlib import sha256
from pathlib import Path

from glyphwire._json import dump

from ..vocabulary.codec import costs
from .data import OUT, archives
from .study import BOOK, provide, tasks
from .wire import INDEXED, KINDS, Catalog, Receiver, Ticket, exchange, pack

SELF = ("L", "G", "X", "P")
FIELDS = ("o200k", "cl100k", "bytes", "messages")


@cache
def price(text):
    return (*costs(text), len(text.encode()), 1)


def measure(frames):
    return dict(zip(FIELDS, map(sum, zip(*(price(s) for s in frames), strict=True)), strict=True))


def totals(records):
    return {k: sum(r[k] for r in records) for k in FIELDS}


def choose(t, values):
    """Only use a one-frame alternate that saves under both tokenizers."""
    baseline = price(pack(t, values, "L"))
    best = 0
    kind = "L"
    for candidate in SELF[1:]:
        if candidate == "P" and len(set(values)) > 64:
            continue
        estimate = price(pack(t, values, candidate))
        delta = min(baseline[i] - estimate[i] for i in (0, 1))
        if delta > best:
            kind, best = candidate, delta
    return kind


def series(items, book, kind, reset):
    records = []
    picked = Counter()
    for index, (t, values) in enumerate(items):
        if index % reset == 0:
            receiver = Receiver(t.stream, t.revision, t.sequence)
        k = choose(t, values) if kind == "auto" else kind
        picked[k] += 1
        _, frames = exchange(receiver, t, values, k, book)
        if len(frames) != (3 if k in INDEXED and index % reset == 0 else 1):
            raise ValueError("unexpected synchronization")
        records.append(measure(frames))
    return records, picked


def ci():
    data = {}
    for reset in (1, 4, 16, 60):
        block = {}
        for k in (*KINDS, "auto"):
            records = []
            by_archive = {}
            picked = Counter()
            for stream, pages in archives().items():
                items = [(Ticket(stream, 1, p.index, len(p.labels)), p.labels) for p in pages]
                metrics, chosen = series(items, BOOK, k, reset)
                by_archive[str(stream)] = totals(metrics)
                picked.update(chosen)
                records += metrics
            block[k] = dict(**totals(records), by_archive=by_archive, picked=picked)
        data[str(reset)] = block
    return data


def source():
    data = Path("runs/name-transfer/sample.json").read_bytes()
    if sha256(data).hexdigest() != Path("results/name-transfer/sample.sha256").read_text().strip():
        raise ValueError("rebuild Study 16 sample")
    return json.loads(data)["tasks"]


def keyword():
    sets = source()
    rows = {}
    for k in (*KINDS, "auto"):
        all_records = []
        for stream, b in enumerate(sets.values(), 11):
            labels = b["truth"]
            book = Catalog(tuple(tuple(r[4]) for r in b["rows"]))
            items = [(Ticket(stream, 1, i, len(labels)), labels) for i in range(64)]
            records, _ = series(items, book, k, 64)
            all_records.append(records)
        rows[k] = [totals(batch) for batch in zip(*all_records, strict=True)]

    def cumulative(data, n):
        return totals(data[:n])

    def cross(k, base):
        # First point after which every later measured horizon saves on both tokenizers.
        misses = [
            n
            for n in range(1, 65)
            if not all(cumulative(rows[k], n)[f] < cumulative(rows[base], n)[f] for f in FIELDS[:2])
        ]
        latest = max(misses, default=0)
        return latest + 1 if latest < 64 else None

    return dict(
        horizons={
            str(n): {k: cumulative(rs, n) for k, rs in rows.items()}
            for n in (1, 2, 4, 8, 16, 32, 64)
        },
        crossover={k: cross(k, "L") for k in rows if k != "L"},
    )


def offline():
    pages = [p for archive in archives().values() for p in archive]
    cases = []
    for p in pages:
        layouts = {}
        for arm in ("pairs", "groups", "default"):
            text, frames = provide(p, arm)
            layouts[arm] = dict(view=measure([text]), wire=measure(frames))
        t = Ticket(p.stream, 1, p.index, len(p.labels))
        selected = choose(t, p.labels)
        cases.append(
            dict(
                page=p.key,
                jobs=len(p.ids),
                distinct=len(set(p.labels)),
                layouts=layouts,
                chosen=selected,
                frames={k: measure([pack(t, p.labels, k, BOOK)]) for k in KINDS},
            )
        )

    def views(subset):
        return {
            k: totals([c["layouts"][k]["view"] for c in subset])
            for k in ("pairs", "groups", "default")
        }

    live = {p.key for p, _ in tasks()}
    answers = [dump(p.answer(t)) for p, t in tasks()]
    return dict(
        pages=len(pages),
        jobs=sum(len(p.labels) for p in pages),
        empty=sum(not p.labels for p in pages),
        ci=ci(),
        keyword=keyword(),
        views=views(cases),
        sample_views=views([c for c in cases if c["page"] in live]),
        host_answers=measure(answers),
        bare_labels=measure([dump(p.labels) for p in pages]),
        cases=cases,
    )


if __name__ == "__main__":
    (OUT / "transport.json").write_text(json.dumps(offline(), indent=2) + "\n")
