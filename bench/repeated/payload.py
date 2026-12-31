"""Wire payload sensitivity only. Compare equivalent outcomes with holds explicit."""

from collections import Counter

from .compiled import bind
from .tasks import cases

LEGEND = "F=failure S=success C=cancelled K=skipped T=timed_out H=hold. One letter per question, in order.\n"


def frames():
    for _, source, items in cases():
        queries = tuple(q for _, q, _ in items)
        batch = bind(source, queries)
        yield dict(
            questions="\n".join(queries),
            words=" ".join(k or "hold" for k in batch.states),
            letters=" ".join(batch.vector),
            vector=batch.vector,
            explained=LEGEND + batch.vector,
        )


def profile():
    import tiktoken

    records = list(frames())
    for enc in ("cl100k_base", "o200k_base"):
        count = tiktoken.get_encoding(enc).encode_ordinary
        totals = Counter()
        for record in records:
            sizes = {k: len(count(v)) for k, v in record.items()}
            totals.update(sizes)
            totals["no_win"] += sizes["vector"] >= sizes["words"]
        once = totals["vector"] + len(count(LEGEND))
        print(enc, dict(totals), "one shared legend", once)


if __name__ == "__main__":
    profile()
