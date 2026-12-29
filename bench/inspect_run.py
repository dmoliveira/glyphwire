"""Reconstruct a model-visible exchange from the synthetic cases and stored replies."""

import argparse
import json

from glyphwire.records import counter

from .audit import Replay, comparable, read_run
from .live import runner


class Recorder(Replay):
    def __init__(self, trace):
        super().__init__(trace)
        self.sent = []

    def chat(self, history, *, cache=False, grammar=None):
        r = super().chat(history, cache=cache, grammar=grammar)
        self.sent.append({"messages": history.copy(), "grammar": grammar, "cache": cache})
        return r


def reconstruct(config, case, row, count):
    layout = config.get("layout", "menu")
    if layout == "workflow":
        from .workflow import cases, verify_turns

        tasks = cases(config["n"], config["seed"], config["families"], config["start"])
        return verify_turns(case, row, {str(t.build): t.rows for t in tasks}, count)
    client = Recorder(row["trace"])
    result = runner(layout)(
        case,
        row["arm"],
        client,
        count,
        constrained=config["constrained"],
        cache=config["cache"],
        layout=layout,
    ).run()
    if comparable(row) != comparable(result):
        raise ValueError("trace mismatch")
    turns = []
    for request, obs in zip(client.sent, row["trace"], strict=True):
        turns.append(
            {
                **request,
                "response": obs["response"],
                "input": obs["input"],
                "output": obs["output"],
                "cached": obs["cached"],
                "wall_ms": obs["wall_ms"],
                "accepted": obs.get("action"),
            }
        )
    return turns


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run")
    p.add_argument("task", nargs="?")
    p.add_argument("--arm", default="wire")
    p.add_argument("--rep", type=int, default=0)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    cfg, cases, rows = read_run(args.run)
    selected = [r for r in rows if r["arm"] == args.arm and r["rep"] == args.rep]
    if not selected:
        p.error("no matching arm and repetition")
    if not args.task:
        for r in selected:
            print(
                f"{r['task_id']:16} {r['outcome']:20} {r['turns']} turns   "
                f"{r['prompt_tokens'] + r['completion_tokens']:5} tokens   {r['elapsed_seconds']:.3f}s"
            )
        return
    row = next((r for r in selected if r["task_id"] == args.task), None)
    if row is None:
        p.error("no matching case")
    case = next(c for c in cases if c.key == args.task)
    turns = reconstruct(cfg, case, row, counter())
    if args.json:
        print(
            json.dumps(
                {"task": case.key, "arm": args.arm, "outcome": row["outcome"], "turns": turns},
                indent=2,
                ensure_ascii=False,
            )
        )
        return
    print(case.key, args.arm, row["outcome"])
    prior = []
    for i, turn in enumerate(turns, 1):
        current = turn["messages"]
        n = len(prior) if current[: len(prior)] == prior else 0
        print(
            f"\n[{i}] {turn['input']} in, {turn['cached']} cached, {turn['output']} out, {turn['wall_ms']:.1f} ms"
        )
        for message in current[n:]:
            print(message["role"].upper(), message["content"], sep="\n")
        print("ASSISTANT", turn["response"], sep="\n")
        prior = current + [{"role": "assistant", "content": turn["response"]}]


if __name__ == "__main__":
    main()
