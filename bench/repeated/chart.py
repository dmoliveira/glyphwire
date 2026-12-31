"""Generate a dependency-free comparison chart directly from the archived observations."""

import argparse

from .study import MODELS, replay
from .tasks import ARMS, ROOT


def chart():
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 740" role="img" aria-labelledby="title desc">',
        '<title id="title">Four ways to route four questions</title>',
        '<desc id="desc">Bars compare total tokens, correct classifications and released verified lists. Each model runs 180 batches twice, with each ordering counted separately.</desc>',
        '<rect width="1100" height="740" rx="18" fill="#0d1b2a"/>',
        '<g font-family="system-ui, sans-serif">',
    ]

    def label(x, y, value, size=17, color="#edf5ff", weight=500):
        parts.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{value}</text>'
        )

    def bar(x, y, n, limit, hue):
        parts.append(f'<rect x="{x}" y="{y - 12}" width="166" height="11" rx="4" fill="#2e4154"/>')
        parts.append(
            f'<rect x="{x}" y="{y - 12}" width="{166 * n / limit:.2f}" height="11" rx="4" fill="{hue}"/>'
        )
        label(x + 178, y, f"{n:,}", 16)

    label(42, 49, "GLYPHWIRE    /    READ-ONLY ROUTING STUDY", 15, "#64dcce", 700)
    label(42, 96, "How much work survives a shorter message?", 34, weight=700)
    label(
        42,
        131,
        "180 workflows · 2 orderings · 4 questions per batch · no prompt cache",
        18,
        "#b7c8da",
    )
    columns = [
        (250, "Total model tokens", "#f6bd71"),
        (530, "Correct / 1,440", "#80b9ff"),
        (806, "Lists returned / 1,008", "#64dcce"),
    ]
    for x, title, hue in columns:
        label(x, 180, title, 17, hue, 700)
    for index, (name, title) in enumerate(
        zip(MODELS, ("Qwen2.5 Coder 1.5B", "SmolLM2 1.7B"), strict=True)
    ):
        rows = replay(ROOT / f"{name}.jsonl")
        top = 218 + index * 216
        label(42, top, title, 20, weight=700)
        for j, (arm, caption) in enumerate(
            zip(
                ARMS,
                ("Four calls", "Batched words", "Batched letters", "Local + two calls"),
                strict=True,
            )
        ):
            selected = [r for r in rows if r["arm"] == arm]
            tokens = sum(r["prompt_tokens"] + r["completion_tokens"] for r in selected)
            correct = sum(
                a == b for r in selected for a, b in zip(r["choices"], r["targets"], strict=True)
            )
            returned = sum(sum(r["delivered"]) for r in selected)
            if sum(sum(r["answerable"]) for r in selected) != 1008 or tokens > 130000:
                raise ValueError("chart scale changed")
            y = top + 39 + j * 38
            label(42, y, caption)
            for (x, _, hue), n, limit in zip(
                columns, (tokens, correct, returned), (130000, 1440, 1008), strict=True
            ):
                bar(x, y, n, limit, hue)
    parts.append('<path d="M42 632 H1058" stroke="#456078"/>')
    label(
        42,
        669,
        "Each list needs an approved question and a verified workflow. Empty lists count as answers.",
        17,
    )
    label(
        42,
        702,
        "The model only suggests filters. It never sees job IDs or runs commands.",
        17,
        "#b7c8da",
    )
    return "\n".join([*parts, "</g></svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = ROOT / "comparison.svg"
    content = chart()
    if args.write:
        path.write_text(content)
    if path.read_text() != content:
        raise ValueError("chart out of date")
