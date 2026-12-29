"""Build a self-contained local report with no dependencies in the viewer."""

import argparse
import json
from pathlib import Path

from .audit import read_run

SUITES = [
    (
        "holdout",
        "Held-out tasks",
        "Ten new cases per family. The host binds reply labels to each choice. All formats get the record optimizer.",
    ),
    (
        "selection",
        "Read-only shortlist",
        "A file or help topic is chosen from an explicit menu. Wire copies a two-letter command such as RA. The bare control uses only the item ID. Missing targets require a hold.",
    ),
    (
        "repository",
        "Repository navigation",
        "Find the correct file from a manifest of this project. Wire assigns IDs that form one token with R. Fixed codes use the ordinary alphabet.",
    ),
    (
        "guided",
        "Short format instruction",
        "No grammar. Wire shows an example code after the menu. Terse verbs and bare IDs receive the same guidance. Plain and skill use the previous menu.",
    ),
    (
        "instructions",
        "Instructions alone",
        "Fresh shortlists for the same questions, without a grammar mask. Wire uses only a menu. The skill arm also pays for the entire skill text on every call.",
    ),
    (
        "records",
        "Tool data filter",
        "The reply is always an item ID or STOP. Wire runs the automatic request filter. Compare it against JSON rows or a column layout built directly.",
    ),
    (
        "confirmation",
        "Fresh edit requests",
        "Wire replies with the variable, operator and number, such as age>=18. Full patches are the controls. New requests vary the name, wording, file and line. Unsupported requests require STOP.",
    ),
    (
        "edit",
        "Selected-line edits",
        "An editor already knows the line. Wire writes an operator and integer. Alpha writes a letter code. Code writes the full short expression. Unsupported requests require STOP.",
    ),
    (
        "primary",
        "Fixed vocabulary",
        "The first design uses fixed uppercase codes and packed tool records. Controls use compact JSON records. Early exits can shorten failed runs.",
    ),
    (
        "free",
        "No grammar mask",
        "Five held-out cases per family. The decoder can generate arbitrary text. One format retry is allowed.",
    ),
    (
        "cached",
        "Cached repairs",
        "Eight held-out repairs with reuse of the same session’s prefix after the first call.",
    ),
    (
        "bound-dev",
        "Pilot · labels",
        "Four development cases per family. A one-use label sits alongside each option.",
    ),
    (
        "linked-dev",
        "Pilot · revised prompts",
        "The next pilot keeps the original IDs and removes premature completion from the test step.",
    ),
]


def dataset(path):
    data = []
    for folder, title, description in SUITES:
        run = path / folder
        if not (run / "summary.json").exists():
            continue
        cfg, cases, rows = read_run(run)
        summary = json.loads((run / "summary.json").read_text())
        records = {}
        questions = {c.key: c.request for c in cases}
        for r in rows:
            key = f"{r['task_id']}/{r['rep']}"
            entry = records.setdefault(
                key, {"task": r["task_id"], "rep": r["rep"], "family": r["family"], "runs": {}}
            )
            entry["runs"][r["arm"]] = dict(
                ok=r["passed"],
                outcome=r["outcome"],
                seconds=r["elapsed_seconds"],
                tokens=r["prompt_tokens"] + r["completion_tokens"],
                turns=r["turns"],
                pos=r["pos"],
                responses=[t["response"] for t in r["trace"]],
            )
        brief = {}
        for name, section in summary.items():
            comparisons = {}
            for arm, c in section["comparisons"].items():

                def fields(group, comparison=c):
                    s = comparison[group]
                    return {
                        k: s[k]
                        for k in (
                            "base",
                            "candidate",
                            "time_saving",
                            "time_ci",
                            "token_saving",
                            "faster",
                        )
                    }

                comparisons[arm] = {
                    "all": fields("all"),
                    "same": fields("same"),
                    "lost": len(c["lost"]),
                    "gained": len(c["gained"]),
                    "extra": len(c["extra_turns"]),
                    "verdict": c["verdict"],
                }
            brief[name] = comparisons
        data.append(
            dict(
                id=folder,
                title=title,
                description=description,
                model=cfg["model"],
                summary=brief,
                questions=questions,
                records=sorted(records.values(), key=lambda r: (r["task"], r["rep"])),
            )
        )
    if not data:
        raise ValueError("no completed suites")
    return data


def build(path):
    template = Path(__file__).with_suffix(".html").read_text()
    payload = json.dumps(dataset(path), separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    probes = path / "offline.json"
    vocab = {}
    if probes.is_file():
        for name, values in json.loads(probes.read_text())["counts"].items():
            vocab[name] = values["one_token_handles"]
    data = json.dumps(vocab, separators=(",", ":")).replace("<", "\\u003c")
    return template.replace("__VOCAB_DATA__", data).replace("__RUN_DATA__", payload)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path("results"))
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    output = args.out or args.root / "index.html"
    output.write_text(build(args.root))
    print(output)
