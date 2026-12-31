"""Generate the offline drill-down. All model data comes from hash-checked runs."""

import argparse
from pathlib import Path

from glyphwire._json import dump

from .report import ARMS
from .study import MODELS, ROOT, replay
from .tasks import expected, fixtures


def explorer():
    cases = {k: (expected(row, target), q) for k, row, q, target in fixtures()}
    observations = {}
    for model in MODELS:
        groups = {}
        for r in replay(ROOT / f"{model}.jsonl"):
            key = r["task_id"]
            value, text = cases[key]
            if r["question"] != text:
                raise ValueError("wrong text")
            entry = groups.setdefault(
                f"{key}/{r['rep']}",
                dict(
                    key=key,
                    rep=r["rep"],
                    run=r["run"],
                    question=text,
                    target=r["target"],
                    authorized=r["approved"],
                    bound=r["bound"],
                    answerable=r["answerable"],
                    result=value if r["bound"] else None,
                    arms={},
                ),
            )
            entry["arms"][r["arm"]] = dict(
                output=" → ".join(s["value"] for s in r["trace"]),
                correct=r["passed"],
                first_correct=r["trace"][0]["proposal"] == r["target"],
                release=r["returned"],
                input=r["prompt_tokens"],
                tokens=r["prompt_tokens"] + r["completion_tokens"],
                turns=r["turns"],
                ms=round(r["elapsed_seconds"] * 1000, 3),
            )
        if len(groups) != 240 or any(set(r["arms"]) != set(ARMS) for r in groups.values()):
            raise ValueError("incomplete groups")
        observations[model] = list(groups.values())
    template = Path(__file__).with_name("explorer.html").read_text()
    return template.replace("__OBSERVATIONS__", dump(observations).replace("<", "\\u003c"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    path = ROOT / "index.html"
    content = explorer()
    if parser.parse_args().write:
        path.write_text(content)
    if path.read_text() != content:
        raise ValueError("report out of date")
