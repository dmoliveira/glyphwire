"""Unscored instruction pilot. No scored examples used here."""

from bench.local import Local
from glyphwire._json import dump

GUIDES = [
    "One action only. Substitute the handle for X.\nread file = RX\nrun suite = TX",
    "Output only the two-letter command: R=read, T=test, followed by the file or suite letter. Example: read file B -> RB.",
    "Reply with one command only. Examples:\nRead file A -> RA\nRun test suite D -> TD",
    "You operate a tool. Return exactly one action, no explanation. Replace the example ID with the requested ID.\nRead file A: RA\nRun test suite A: TA",
    "Return exactly one allowed action. Only output the code. R=read, T=test.\nAllowed: RA RB RC RD TA TB TC TD",
]
TASKS = [
    ("Read file C.", "RC"),
    ("Run suite B.", "TB"),
    ("Open D for inspection.", "RD"),
    ("Please test A.", "TA"),
]


def main():
    local = Local()
    for i, g in enumerate(GUIDES):
        for prompt, expected in TASKS:
            r = local.chat([{"role": "system", "content": g}, {"role": "user", "content": prompt}])
            emitted = r["choices"][0]["message"]["content"]
            print(
                dump(
                    dict(
                        guide=i,
                        question=prompt,
                        expected=expected,
                        output=emitted,
                        passed=emitted.strip() == expected,
                        usage=r["usage"],
                    )
                ),
                flush=True,
            )


if __name__ == "__main__":
    main()
