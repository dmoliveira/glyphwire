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
        "transfer",
        "Six tool settings",
        "Wire compacts only the named tool result. Both arms answer with an ID or STOP. The tiny control stays unchanged. Each family has 16 distinct synthetic cases, including four without a match.",
    ),
    (
        "selective",
        "Two-tool allowlist",
        "Wire filters only the named event stream and worker log. The original result and filter-all controls answer the same fresh cases. Preparation is included.",
    ),
    (
        "grids",
        "Tables, first design",
        "Wire separates vectors of IDs and values. Test the same 48 tables with CSV, TOON, minified JSON, Caveman Engine and ordinary columns. Conversion precedes the clock.",
    ),
    (
        "journal",
        "Logs, first design",
        "Wire factors common pieces into a JSON template. Compare original logs, exact repeats, RTK OSS log and two Caveman components. Conversion precedes the clock. No recovery call.",
    ),
    (
        "rowgrids",
        "Tables, revised",
        "Wire keeps IDs beside their values and can move only constant columns into the header. New cases use the same schemas. Conversion precedes the clock.",
    ),
    (
        "rowlogs",
        "Logs, revised",
        "Wire writes a common line pattern followed by one row per observation or run. New logs use the same schemas. Conversion precedes the clock. No recovery call.",
    ),
    (
        "labellogs",
        "Logs with labels",
        "Wire preserves all changing name=value pairs and shares constant terms. Compare with the original, the previous layout, RTK OSS log and two Caveman components. Conversion precedes the clock. No recovery call.",
    ),
    (
        "host",
        "Codex MCP client",
        "A real Codex app server reads a synthetic table directly or through the unrestricted row adapter. The timer includes MCP, conversion and the local Qwen decision. No hosted planner.",
    ),
    (
        "guarded",
        "Codex MCP retest",
        "Wire keeps fully varying and number-heavy tables unchanged. Compare a direct MCP call and the previous unrestricted row mode in one fresh run. Time includes MCP, conversion and the local Qwen decision.",
    ),
    (
        "logclient",
        "Codex MCP logs",
        "A Codex app server reads a structured log. Qwen3 4B chooses an ID or stops. The clock includes the tool call and the cost of preserving labels on each line.",
    ),
    (
        "lookclient",
        "Codex MCP lookup",
        "All three arms ask for a full table with the same explicit field and value. The new adapter changes the layout only on a unique match. The clock includes MCP, conversion and the local model.",
    ),
    (
        "symbols",
        "Git code navigation",
        "Each tool call runs git grep on a pinned repository revision through the Codex MCP client. Wire wraps a JSON symbol index. Compare direct JSON and short text. The timer includes Git, transport and local inference.",
    ),
    (
        "coder-logs",
        "Coder 1.5B · Logs",
        "Replay the labelled log test using Qwen2.5 Coder 1.5B. The Codex client, tool outputs and request text are identical to experiment 23. Compare scores within the same checkpoint.",
    ),
    (
        "coder-lookup",
        "Coder 1.5B · Lookup",
        "Replay the typed lookup using Qwen2.5 Coder 1.5B. This repeats experiment 24 with the same task order, conditions and three tool outputs.",
    ),
    (
        "coder-git",
        "Coder 1.5B · Git",
        "Replay Git navigation using Qwen2.5 Coder 1.5B. Compare against direct JSON and short text on the same source revision and client path as experiment 25.",
    ),
    (
        "workflow",
        "Agent-selected CI logs",
        "The local model picks one of two read-only CI tools in the Python OpenAI Agents SDK. Compare original log lines, TSV and the labels adapter. Timing includes planning, the call, follow-ups and validation.",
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
