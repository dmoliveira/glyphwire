"""Unscored follow-up examining both directions and a restricted decoder."""

from bench.local import Local
from bench.pilot import TASKS
from glyphwire import decode
from glyphwire._json import dump
from glyphwire.grammar import grammar
from glyphwire.guide import guide


def pairs(*texts):
    return [
        {"role": ["system", "user", "assistant"][0 if not i else 2 - i % 2], "content": text}
        for i, text in enumerate(texts)
    ]


PROMPTS = [
    pairs(guide("read", "test")),
    pairs(
        "Reply with the command only. Read commands: RA RB RC RD. Test suite commands: TA TB TC TD. The second letter is the ID."
    ),
    pairs(
        "Choose the command. Output just its code.\nRead file: A=RA B=RB C=RC D=RD\nRun suite: A=TA B=TB C=TC D=TD"
    ),
    pairs(
        "Return a two-letter action only. R reads a file. T runs a suite. Second letter = ID.",
        "Read file B.",
        "RB",
        "Run suite D.",
        "TD",
    ),
    pairs(
        "Select one tool call. Copy the matching code exactly. No explanation.\nRA read A\nRB read B\nRC read C\nRD read D\nTA test A\nTB test B\nTC test C\nTD test D"
    ),
]


def main():
    local = Local()
    for i, history in enumerate(PROMPTS):
        for prompt, expected in TASKS:
            for restricted in (False, True):
                g = grammar([decode(x + y) for x in "RT" for y in "ABCD"]) if restricted else None
                r = local.chat(history + [{"role": "user", "content": prompt}], grammar=g)
                emitted = r["choices"][0]["message"]["content"]
                print(
                    dump(
                        dict(
                            guide=i,
                            question=prompt,
                            restricted=restricted,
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
