"""Replay a finite host-side edit menu. Only checks supplied by the host drive selection."""

import argparse
import ast
import json
import math
import platform
import random
import shutil
import subprocess
import tempfile
import time
from collections import Counter
from pathlib import Path

from glyphwire._json import dump
from glyphwire._version import VERSION
from glyphwire.delta import select_frame
from glyphwire.labels import restore_labels

from .delivery import require
from .edits import REF, interpret
from .native import OPS, cases, digest, reference
from .stats import percentile

ARCHIVE = Path("results/verified-edits.json")
BASELINE = Path("results/menu-only-edits.json")
LITERALS = (0, 1, 2, 3, 17, 18, 99, 100, 998, 999)
SEED = 642079
REPEAT = 100
DOMAIN = range(-128, 1025)


def read_tests(text):
    """Parse only the generated CI fixture. Never treat an arbitrary tool as a test oracle."""
    pairs = []
    for line in text.splitlines():
        fields = dict(word.split("=", 1) for word in line.split(" "))
        pairs.append([int(fields["input"]), {"True": True, "False": False}[fields["expected"]]])
    return pairs


def frame(source, checks, ops):
    # Neither the expected expression nor any private examples are supplied here.
    _, var, _, literal = source.splitlines()[1].split()
    return dict(
        ref="A",
        line=2,
        source=source,
        current=source,
        checks=checks,
        choices=[var + op + literal for op in ops],
    )


def original(task):
    visible = read_tests(task.log("raw"))
    restored = read_tests(restore_labels(task.packet("labels")))
    require(visible == restored and len(visible) == len(task.inputs), "test pairs changed")
    return frame(task.source, visible, OPS)


def validate(body, reply, truth):
    """Independently parse the preview. Omit every shown input from evaluation."""
    if reply["status"] not in ("held", "preview"):
        require("source" not in reply, "unexpected source")
        return 0, 0
    after = reply.get("source", body["source"])
    excluded = {x for x, _ in body["checks"]}
    func = ast.parse(after).body[0]
    variable = func.args.args[0].arg
    expr = func.body[0].value
    n = failed = 0
    for x in DOMAIN:
        if x in excluded:
            continue
        got = interpret(expr, x, variable)
        expected = truth(x)
        failed += type(got) is not type(expected) or got != expected
        n += 1
    return n, failed


def menu_control(body):
    """Replay the original, insufficient menu-only rule on the fixed test grammar."""
    src = body["source"]
    _, var, current, literal = src.splitlines()[1].split()

    def passes(op):
        return all(
            type(REF[op](x, int(literal))) is type(expected)
            and REF[op](x, int(literal)) == expected
            for x, expected in body["checks"]
        )

    if passes(current):
        return {"status": "held"}
    options = [choice[len(var) : -len(literal)] for choice in body["choices"]]
    accepted = [op for op in options if passes(op)]
    if not accepted:
        return {"status": "no-match"}
    if len(accepted) > 1:
        return {"status": "ambiguous", "matches": len(accepted)}
    op = accepted[0]
    return {
        "status": "preview",
        "reply": var + op + literal,
        "source": src.replace(f" {current} ", f" {op} "),
    }


def grid(choose):
    # Use a different starting type so every task needs a change. The two
    # indistinguishable edits x+0 and x-0 must stay ambiguous, even if equivalent.
    rng = random.Random(SEED)
    output = []
    for n in LITERALS:
        for op, target in REF.items():
            before = "+" if type(target(0, n)) is bool else ">"
            source = f"def scale(x):\n    return x {before} {n}\n"
            checks = [[x, target(x, n)] for x in (n - 1, n, n + 1)]
            body = frame(source, checks, rng.sample(list(REF), len(REF)))
            reply = choose(body)
            additional = {}
            if reply["status"] == "needs-check":
                x = reply["input"]
                require(x not in (n - 1, n, n + 1), "repeated example")
                answer = [x, target(x, n)]
                body["checks"].append(answer)
                additional["requested"] = answer
                reply = choose(body)
            if n == 0 and op in {"+", "-"}:
                require(
                    reply == {"status": "ambiguous", "matches": 2}, "equal candidates must abstain"
                )
            else:
                require(
                    reply["status"] == "preview" and reply["reply"] == f"x{op}{n}",
                    "grid choice mismatch",
                )
            unseen, failed = validate(body, reply, lambda x, fn=target, k=n: fn(x, k))
            require(not failed, "grid holdout failed")
            output.append(
                dict(target=f"x{op}{n}", status=reply["status"], unseen=unseen, **additional)
            )
    return output


def controls(choose):
    source = "def qualifies(age):\n    return age > 18\n"
    # The real rule is >= 18. One shown example cannot identify it when the
    # menu contains only <= 18 and > 18. The second test exposes the error.
    weak = frame(source, [[18, True]], (">", "<="))

    def truth(x):
        return x >= 18

    result = choose(weak)
    unseen, errors = validate(weak, result, truth)
    other = {}
    if choose is menu_control:
        require(result["reply"] == "age<=18" and errors == unseen == 1152, "counterexample changed")
    else:
        require(
            result == {"status": "needs-check", "input": 19} and unseen == 0,
            "missed counterexample",
        )
        outside = frame(source, [[16, False], [17, False], [18, True], [19, True]], OPS)
        proposal = choose(outside)
        n, wrong = validate(outside, proposal, lambda x: x >= 18 and x != 65)
        require(proposal["reply"] == "age>=18" and wrong == 1, "outside grammar control")
        other["outside_grammar"] = dict(**outside, result=proposal, unseen=n, wrong=wrong)
    extra = choose(dict(weak, checks=[[18, True], [19, True]]))
    ambiguous = choose(frame(source, [[18, True]], OPS))
    held = choose(frame(source, [[17, False]], OPS))
    require(
        extra == {"status": "no-match"}
        and ambiguous == {"status": "ambiguous", "matches": 2}
        and held == {"status": "held"},
        "unsafe fallback",
    )
    return dict(
        omitted_target=dict(**weak, result=result, unseen=unseen, wrong=errors),
        with_additional_check=extra,
        full_menu=ambiguous,
        insufficient_evidence_for_change=held,
        **other,
    )


def timing(values):
    require(
        len(values) == 32 and all(type(n) is int and n > 0 and math.isfinite(n) for n in values),
        "bad timing",
    )
    return {f"p{q}": percentile(values, q / 100) for q in (50, 95, 99)}


def measure(cli, jobs):
    command = shutil.which(cli)
    if not command:
        raise ValueError("specify the installed CLI")
    command = str(Path(command).absolute())
    with tempfile.TemporaryDirectory() as folder:

        def run(arg, body=""):
            return subprocess.check_output(
                [command, arg],
                input=body,
                cwd=folder,
                timeout=30,
                text=True,
            )

        require(run("--version").strip() == f"glyphwire {VERSION}", "wheel version mismatch")
        rows = []
        for task, body, expected in jobs:
            text = dump(body)
            start = time.perf_counter_ns()
            result = run("edit-select", text)
            cold = time.perf_counter_ns() - start
            require(json.loads(result) == expected, "installed preview differs")
            start = time.perf_counter_ns()
            for _ in range(REPEAT):
                value = select_frame(body)
            warm = time.perf_counter_ns() - start
            require(value == expected, "repeat mismatch")
            rows.append(
                dict(
                    task=task, cli_ns=cold, api_batch_ns=warm, output_sha256=digest(dump(expected))
                )
            )
        require(not list(Path(folder).iterdir()), "modified the working directory")
    return dict(
        platform=f"{platform.system()} {platform.release()} {platform.machine()}",
        python=platform.python_version(),
        version=VERSION,
        model_calls=0,
        runs=rows,
    )


def build(*, cli=None, receipt=None, choose=select_frame):
    jobs, attempts = [], []
    for task in cases():
        body = original(task)
        result = choose(body)
        expect = "held" if task.current == task.expected else "preview"
        require(result["status"] == expect, "wrong decision")
        unseen, errors = validate(body, result, lambda x, t=task: reference(t.expected, x, t.limit))
        require(unseen == len(DOMAIN) - len(task.inputs) and not errors, "hidden check failed")
        attempts.append(
            dict(
                task=task.key,
                visible=len(body["checks"]),
                unseen=unseen,
                errors=errors,
                input_sha256=digest(dump(body)),
                result=result,
            )
        )
        jobs.append((task.key, body, result))
    if cli:
        receipt = measure(cli, jobs)
    # Archived measurements predate the read adapter.
    require(
        receipt["version"] == (VERSION if cli else "0.3.0") and receipt["model_calls"] == 0,
        "invalid environment",
    )
    for row, (task, _, result) in zip(receipt["runs"], jobs, strict=True):
        require(
            row["task"] == task and row["output_sha256"] == digest(dump(result)),
            "mismatched preview",
        )
    cold = timing([r["cli_ns"] for r in receipt["runs"]])
    warm = timing([r["api_batch_ns"] for r in receipt["runs"]])
    extended = grid(choose)
    return dict(
        receipt=receipt,
        latency_ns=dict(cold_cli=cold, warm_batch=warm, calls_per_batch=REPEAT),
        counts=dict(
            original=dict(Counter(a["result"]["status"] for a in attempts)),
            grid=dict(Counter(a["status"] for a in extended)),
            original_unseen=sum(a["unseen"] for a in attempts),
            grid_unseen=sum(a["unseen"] for a in extended),
        ),
        original=attempts,
        grid=extended,
        controls=controls(choose),
    )


def verify():
    for path, choose in [(BASELINE, menu_control), (ARCHIVE, select_frame)]:
        archive = json.loads(path.read_text())
        require(
            archive == build(receipt=archive["receipt"], choose=choose), "edit evidence changed"
        )
    return archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ARCHIVE)
    arg = parser.add_mutually_exclusive_group(required=True)
    arg.add_argument(
        "--cli", help="time an installed Glyphwire executable, requires a new --out file"
    )
    arg.add_argument(
        "--check", action="store_true", help="replay choices, hidden tests and timing calculations"
    )
    args = parser.parse_args()
    if args.check:
        if args.out == ARCHIVE:
            verify()
        archive = json.loads(args.out.read_text())
        report = build(receipt=archive["receipt"])
        require(report == archive, "edit-selection archive changed")
    else:
        if args.out.exists():
            parser.error("choose a new output path")
        report = build(cli=args.cli)
        with args.out.open("x") as stream:
            stream.write(json.dumps(report, indent=2) + "\n")
    print(
        dump(report["counts"]),
        dump(report["latency_ns"]),
        sum("requested" in a for a in report["grid"]),
        "additional examples",
    )


if __name__ == "__main__":
    main()
