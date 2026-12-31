"""Draw the replication results from the checked aggregate data."""

import json

from .study import OUT


def draw(rows):
    ink = "#102b3c"
    muted = "#456074"
    teal = "#08786e"
    sky = "#1a65a6"
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="680" viewBox="0 0 1160 680" role="img" aria-labelledby="title desc">',
        '<title id="title">Eight Git snapshots in one payload</title>',
        '<desc id="desc">Token reductions for two repositories and local tool timing with paired 95% intervals. Only the Glyphwire inventory clears both thresholds.</desc>',
        '<rect width="1160" height="680" rx="20" fill="#f4f8fa"/>',
    ]

    def label(x, y, text, size=18, color=ink, weight=400, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{text}</text>'
        )

    def line(x, y, x2, y2, color, width=1):
        svg.append(
            f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>'
        )

    label(
        42,
        44,
        "GLYPHWIRE    /    RESEARCH     +     02 REPOSITORIES     /     200 COMMITS",
        15,
        teal,
        700,
    )
    label(42, 99, "Eight Git snapshots in one payload", 42, ink, 700)
    label(
        42,
        138,
        "Fixed format by task vs. one plain JSON batch   •   2,700 local Codex calls across three methods",
        20,
        muted,
    )
    label(42, 195, "Read", 19, ink, 700)
    label(207, 195, "Repository", 19, ink, 700)
    label(363, 195, "Fewer payload tokens", 19, ink, 700)
    label(715, 195, "Time saved  /  95% interval", 19, ink, 700)
    for i, text in enumerate(("−80%", "0", "+80%")):
        label(720 + 149 * i, 222, text, 15, muted, 400, "middle")
    for i, kind in enumerate(("inventory", "review", "activity")):
        y = 265 + 107 * i
        line(42, y - 29, 1116, y - 29, "#cfdee5")
        label(42, y + 24, ["Inventory", "Review", "Activity"][i], 19, ink, 700)
        line(869, y - 25, 869, y + 68, "#8aa0b1", 1.5)
        for j, repo in enumerate(("glyphwire", "caveman")):
            item = rows[repo + "/" + kind]["arms"]["fixed"]
            tokens = item["token_savings"][0]
            center = y + 43 * j
            label(207, center + 6, repo.capitalize(), 18, muted)
            line(364, center, 589, center, "#dfe9ed", 15)
            if tokens:
                line(364, center, 364 + 2.25 * tokens, center, teal, 15)
            label(667, center + 6, f"{tokens:.1f}%", 18, teal, 700, "end")
            lo, hi = item["ci"]
            time = item["time_saving"]
            color = sky if item["qualified"] else muted

            def pos(v):
                return 869 + 149 * v / 80

            line(pos(lo), center, pos(hi), center, color, 3)
            for value in (lo, hi):
                line(pos(value), center - 6, pos(value), center + 6, color, 2)
            svg.append(f'<circle cx="{pos(time)}" cy="{center}" r="7" fill="{color}"/>')
            label(1116, center + 6, f"{time:+.1f}%", 18, color, 700, "end")
    line(42, 559, 1116, 559, "#cfdee5")
    label(42, 599, "Only the Glyphwire inventory cleared both thresholds.", 22, sky, 700)
    label(
        42,
        635,
        "Token counts use o200k_base. Intervals resample eight-commit windows. No model inference was timed.",
        18,
        muted,
    )
    return "\n".join([*svg, "</svg>", ""])


if __name__ == "__main__":
    (OUT / "comparison.svg").write_text(draw(json.loads((OUT / "replication.json").read_text())))
