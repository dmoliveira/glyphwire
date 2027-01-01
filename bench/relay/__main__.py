"""Try a group reference on a fixed public CI snapshot without a model or network."""

import argparse

from glyphwire._json import dump, load

from .data import OUT
from .guard import Bound
from .references import ARMS, MODELS, RULES, cases


def demo(key, arm, model, proposal=None):
    page, rule = next((p, t) for p, t in cases() if p.key == key)
    request = Bound(page, rule, arm)
    if proposal is None:
        records = map(load, (OUT / "references.jsonl").read_text().splitlines())
        proposal = next(
            r["reply"] for r in records if (r["task"], r["arm"], r["model"]) == (key, arm, model)
        )
        source = model
    else:
        source = "manual"
    return dict(
        repo=page.repo,
        run=page.run,
        question=RULES[rule][0],
        layout=arm,
        tool=request.view,
        frames=request.frames,
        source=source,
        reply=proposal,
        result=request.finish(proposal),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=[p.key for p, _ in cases()], default="3-33")
    parser.add_argument("--format", choices=ARMS, default="words")
    parser.add_argument("--model", choices=MODELS, default=MODELS[0])
    parser.add_argument("--reply", help="Test a manual reply instead of replaying a recording")
    args = parser.parse_args()
    print(dump(demo(args.case, args.format, args.model, args.reply)))


if __name__ == "__main__":
    main()
