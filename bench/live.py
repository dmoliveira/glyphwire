"""Matched local experiments. Raw observations are flushed after every task."""

import argparse
import hashlib
import json
import platform
import random
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from glyphwire._json import dump
from glyphwire.records import counter

from . import confirmation, controls, deltas, navigation, records, selection, variety
from .agent import Agent, message
from .languages import ARMS
from .local import Local
from .tasks import tasks

FAMILIES = ("route", "lookup", "handoff", "repair")
DEFAULT_ARMS = ("english", "json", "brief", "wire", "letters", "brief_table")


def schedule(cases, arms, seed, cycles):
    """Random complete blocks in two sweeps with reverse positions on the second."""
    rng = random.Random(seed)
    for cycle in range(cycles):
        order = {}
        for task in cases:
            group = [a for a in arms if task.rows or a not in ("letters", "brief_table")]
            if len(group) < 2:
                raise ValueError("need at least two distinct arms per task")
            rng.shuffle(group)
            order[task.key] = group
        for reverse in range(2):
            sweep = list(cases)
            rng.shuffle(sweep)
            for task in sweep:
                group = order[task.key][:: (-1 if reverse else 1)]
                for pos, arm in enumerate(group):
                    yield task, arm, 2 * cycle + reverse, pos


def signature(cases):
    return hashlib.sha256(dump([asdict(t) for t in cases]).encode()).hexdigest()


def stamp():
    return datetime.now(UTC).isoformat(timespec="seconds")


def runner(layout):
    if layout in ("host", "guarded", "logclient", "lookclient", "symbols"):
        from .host import ThroughClient

        return ThroughClient
    if layout in controls.ARMS:
        return controls.Prepared
    if layout == "selective":
        return variety.Selective
    if layout == "transfer":
        return variety.Transfer
    if layout == "records":
        return records.Extractor
    if layout in ("selection", "repository", "guided"):
        return selection.Router
    return deltas.DeltaAgent if layout in {"delta", "expression"} else Agent


def generate_cases(layout, n, seed, families, start):
    if layout == "workflow":
        from .workflow import cases

        return cases(n, seed, families, start)
    if layout in ("host", "guarded", "logclient", "lookclient"):
        from .host import cases

        return cases(n, seed, families, start)
    if layout == "symbols":
        from .symbols import cases

        return cases(n, seed, families, start)
    if layout in controls.ARMS:
        return controls.cases(layout, n, seed, families, start)
    if layout in ("transfer", "selective"):
        return variety.cases(n, seed, families, start)
    if layout == "repository":
        return navigation.cases(n, seed, families, start)
    if layout == "records":
        return records.cases(n, seed, families, start)
    if layout in ("selection", "guided"):
        return selection.cases(n, seed, families, start)
    if layout == "expression":
        return confirmation.cases(n, seed, families, start)
    if layout == "delta":
        return deltas.cases(n, seed, families, start)
    if not set(families).issubset(FAMILIES):
        raise ValueError("unexpected case families")
    return tasks(n, seed, families, start)


def run(args, *, client=None, metadata=None):
    import tiktoken

    if args.layout != "menu" and set(args.arms).intersection({"letters", "brief_table"}):
        raise ValueError("bound layout requires --arms english json brief wire or a subset")
    permitted = {
        **controls.ARMS,
        "guarded": ("brief", "wide", "wire"),
        "lookclient": ("brief", "wide", "wire"),
        "logclient": ("brief", "wire"),
        "symbols": ("brief", "text", "wire"),
        "guided": selection.GUIDED,
        "repository": navigation.ARMS,
        "records": records.ARMS,
        "transfer": ("brief", "wire"),
        "selective": variety.SELECTIVE_ARMS,
        "selection": (*selection.ARMS, "skill"),
        "delta": deltas.ARMS,
    }.get(args.layout, ARMS)
    if not set(args.arms).issubset(permitted):
        raise ValueError("arm incompatible with profile")
    cases = generate_cases(args.layout, args.n, args.seed, args.families, args.start)
    steps = list(schedule(cases, args.arms, args.seed, args.cycles))
    if (
        args.cycles < 1
        or len(set(args.arms)) != len(args.arms)
        or len({c.key for c in cases}) != len(cases)
    ):
        raise ValueError("positive cycles, unique arms and families required")
    count = counter()
    count("warm counter")
    llm = client or Local()
    props = llm.request("/props")
    if props["total_slots"] != 1:
        raise ValueError("run with a single slot")
    config = dict(
        layout=args.layout,
        seed=args.seed,
        n=args.n,
        start=args.start,
        families=args.families,
        arms=args.arms,
        cycles=args.cycles,
        constrained=not args.free,
        cache=args.cache,
        expected=len(steps),
        cases_sha256=signature(cases),
        model=Path(props["model_path"]).name,
        build=props["build_info"],
        ctx=props["default_generation_settings"]["n_ctx"],
        platform=platform.system() + " " + platform.release() + " " + platform.machine(),
        python=platform.python_version(),
        tiktoken=tiktoken.__version__,
        temperature=0,
        generation_seed=72,
        max_tokens=96,
    )
    if metadata:
        config["transport"] = metadata
    target = Path(args.out)
    if args.resume:
        old = json.loads((target / "config.json").read_text())
        old.setdefault("layout", "menu")
        if {k: old[k] for k in config} != config:
            raise ValueError("resume requires identical parameters")
        rows = [
            json.loads(line) for line in (target / "observations.jsonl").read_text().splitlines()
        ]
        for row, (task, arm, rep, pos) in zip(rows, steps[: len(rows)], strict=True):
            if (row["task_id"], row["arm"], row["rep"], row["pos"]) != (task.key, arm, rep, pos):
                raise ValueError("unexpected partial file ordering")
        start = len(rows)
    else:
        target.mkdir(parents=True, exist_ok=False)
        (target / "config.json").write_text(
            json.dumps({**config, "started": stamp()}, indent=2) + "\n"
        )
        start = 0
    print(dump(config), flush=True)
    for _ in range(2):
        llm.chat([message("user", "Return just the word ready.")])
    with (target / "observations.jsonl").open("a") as out:
        for i, (task, arm, rep, pos) in enumerate(steps[start:], start):
            row = runner(args.layout)(
                task,
                arm,
                llm,
                count,
                constrained=not args.free,
                cache=args.cache,
                layout=args.layout,
            ).run()
            row.update(rep=rep, pos=pos, index=i, utc=stamp())
            print(dump(row), file=out, flush=True)
            print(
                i + 1,
                "/",
                len(steps),
                task.key,
                arm,
                row["outcome"],
                row["elapsed_seconds"],
                flush=True,
            )
    print("Completed", len(steps), "observations", stamp(), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True)
    p.add_argument(
        "--layout",
        choices=[
            "menu",
            "bound",
            "linked",
            "combined",
            "delta",
            "expression",
            "selection",
            "records",
            "repository",
            "guided",
            "transfer",
            "selective",
            *controls.ARMS,
        ],
        default="menu",
    )
    p.add_argument("--seed", type=int, default=811)
    p.add_argument("--n", type=int, default=1, help="tasks per family")
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--cycles", type=int, default=1, help="each cycle includes both orders")
    p.add_argument(
        "--families",
        nargs="+",
        choices=(
            *FAMILIES,
            *variety.FAMILIES,
            *controls.FAMILIES["grids"],
            *controls.FAMILIES["journal"],
            "edit",
            "unsupported",
            "source",
            "help",
            "absent",
            "checks",
            "offices",
            "navigate",
            "unlisted",
        ),
    )
    p.add_argument(
        "--arms",
        nargs="+",
        choices=[
            *ARMS,
            "alpha",
            "code",
            "bare",
            "columns",
            "skill",
            "fixed",
            "plain",
            "alltools",
            "keyed",
            "template",
            "csv",
            "toon",
            "engine",
            "trim",
            "rtk",
            "runs",
        ],
    )
    p.add_argument(
        "--cache", action="store_true", help="reuse prefixes only after turn one in a session"
    )
    p.add_argument("--free", action="store_true", help="disable grammar masks in all arms")
    p.add_argument("--resume", action="store_true")
    args = p.parse_args()
    if args.layout == "guided":
        if not args.free:
            p.error("guided compares instruction-only formats and requires --free")
        args.families = args.families or ["source", "help", "absent"]
        args.arms = args.arms or list(selection.GUIDED)
    if args.layout == "repository":
        args.families = args.families or ["navigate", "unlisted"]
        args.arms = args.arms or list(navigation.ARMS)
    if args.layout in controls.ARMS:
        args.families = args.families or list(controls.FAMILIES[args.layout])
        args.arms = args.arms or list(controls.ARMS[args.layout])
        controls.check_controls(args.layout)
    if args.layout == "selective":
        args.families = args.families or list(variety.FAMILIES)
        args.arms = args.arms or list(variety.SELECTIVE_ARMS)
    if args.layout == "transfer":
        args.families = args.families or list(variety.FAMILIES)
        args.arms = args.arms or ["brief", "wire"]
    if args.layout == "records":
        args.families = args.families or ["checks", "offices"]
        args.arms = args.arms or list(records.ARMS)
    if args.layout == "selection":
        args.families = args.families or ["source", "help", "absent"]
        args.arms = args.arms or list(selection.ARMS)
    if args.families is None:
        args.families = (
            ["edit", "unsupported"] if args.layout in {"delta", "expression"} else list(FAMILIES)
        )
    if args.arms is None:
        args.arms = (
            list(deltas.ARMS)
            if args.layout == "delta"
            else list(DEFAULT_ARMS if args.layout == "menu" else DEFAULT_ARMS[:4])
        )
    run(args)


if __name__ == "__main__":
    main()
