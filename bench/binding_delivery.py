"""Verify one original question per real client, with a scripted loopback provider."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from glyphwire import CIHistory
from glyphwire._json import dump
from glyphwire._version import VERSION
from glyphwire.job_page import make_binding
from glyphwire.read_examples import examples
from glyphwire.read_server import bind_files

from .delivery import HOSTS, dumps, require, run_client
from .read_delivery import MARK, ReadCheck

CASES = {
    "answer": (
        "What task failed on build 72?",
        {"status": "answer", "value": "linux"},
    ),
    "missing": ("What job was skipped?", {"status": "missing"}),
    "scope": ("Which job timed out?", {"status": "defer", "reason": "scope"}),
    "request": ("Which job failed? Then rerun it.", {"status": "defer", "reason": "unrecognized"}),
    "unverified": (
        "Which job returned exit code 1?",
        {"status": "defer", "reason": "unrecognized"},
    ),
    "damaged": ("Which job failed?", {"status": "defer", "reason": "history"}),
    "changed": ("Which job failed?", {"status": "defer", "reason": "snapshot"}),
    "job_id": ("Which job failed?", {"status": "answer", "value": 502}),
    "zero_count": ("How many jobs timed out?", {"status": "answer", "value": 0}),
    "job_removed": ("Which job failed?", {"status": "defer", "reason": "inventory"}),
}


LIST_CASES = {
    "many_ids": ("Which jobs failed?", {"status": "answer", "value": [501, 502]}),
    "no_ids": ("Which jobs timed out?", {"status": "answer", "value": []}),
    "lost_row": ("Which jobs failed?", {"status": "defer", "reason": "inventory"}),
}


def length(mode):
    if mode in ("job_removed", "lost_row"):
        return 1
    return 2 if mode in ("job_id", "zero_count") or mode in LIST_CASES else 5


class BindingCheck(ReadCheck):
    def __init__(self, host, mode):
        super().__init__(host, "answer")
        self.mode = mode
        self.rows = length(mode)
        self.question, expected = (LIST_CASES if mode in LIST_CASES else CASES)[mode]
        self.expected = dump(expected)
        self.final = {"answer": "VALUE", "missing": "ABSENT", "defer": "HOLD"}[expected["status"]]

    def files(self, project):
        files = examples()
        if self.mode in ("job_id", "zero_count", "job_removed") or self.mode in LIST_CASES:
            data = files["jobs"]
            if self.mode in LIST_CASES:
                for row in data["jobs"]:
                    row["conclusion"] = "failure"
                data["jobs"].reverse()
            for row in data["jobs"]:
                row["name"] = MARK
            spec = make_binding(63, 2, data, self.question)
            if self.mode in ("job_removed", "lost_row"):
                data["jobs"].pop(0)
                data["total_count"] -= 1
            source = project / "jobs page.json"
            request = project / "workflow request.json"
            source.write_text(dump(data))
            request.write_text(dump(spec))
            return ["--reads", str(source), "--bind", str(request)]
        data = files["history"]
        spec = files["ci-binding"]
        spec["question"] = self.question
        for row in data["rows"]:
            row["suite"] = MARK
        ci = spec["ci"]
        ci["receipt"] = CIHistory(ci["build"], ci["expected"]).receipt(data)
        if self.mode == "damaged":
            # A valid job changes after the producer sent a separate receipt.
            data["rows"][1]["state"] = "passed"
        source = project / "job history.json"
        request = project / "question and plan.json"
        source.write_text(dump(data))
        request.write_text(dump(spec))
        return ["--reads", str(source), "--bind", str(request)]

    def verify_config(self, target, args):
        _, _, pin, _ = bind_files(target[1], target[3])
        require(args[-7:] == ["read", "--serve", *target[1:], "--pin", pin], "unbound CLI")
        if self.mode == "changed":
            path = Path(target[3])
            path.write_text(
                dump(json.loads(path.read_bytes()) | {"question": "What job was skipped?"})
            )

    def receive(self, msg):
        require(self.question not in dumps(msg), "original question present in provider request")
        result = super().receive(msg)
        self.stats.update(question_absent=True, glyphwire=VERSION)
        return result


def validate(rows, require_all=True, *, cases=CASES):
    seen = set()
    for r in rows:
        key = r["host"], r["mode"]
        require(
            key[0] in HOSTS and key[1] in cases and key not in seen, "unknown or duplicate check"
        )
        seen.add(key)
        require(
            r["status"] == cases[key[1]][1]["status"] and r["exact"] is True, "incorrect status"
        )
        require(
            r["glyphwire"] == VERSION and r["model_calls"] == 0 and r["rows"] == length(key[1]),
            "version or counts",
        )
        require(r["raw_marker_absent"] and r["question_absent"], "test marker appeared")
        require(r["requests"] == 2 + int(r.get("auxiliary_probe", False)), "provider requests")
    if require_all:
        require(seen == {(h, m) for h in HOSTS for m in cases}, "missing client checks")
    return seen


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    p.add_argument(
        "--lists", action="store_true", help="check the three extra list cases separately"
    )
    p.add_argument("--cli")
    p.add_argument("hosts", nargs="*")
    p.add_argument("--mode", choices=[*CASES, *LIST_CASES], action="append")
    args = p.parse_args()
    cases = LIST_CASES if args.lists else CASES
    if args.mode and not set(args.mode) <= cases.keys():
        p.error("select modes from the same suite, using --lists for list questions")
    if args.out is None:
        args.out = Path("results/accuracy", "list-clients.jsonl" if args.lists else "clients.jsonl")
    rows = (
        [json.loads(line) for line in args.out.read_text().splitlines()]
        if args.out.exists()
        else []
    )
    if not args.cli:
        if args.hosts or args.mode:
            p.error("select clients only with --cli")
        print("verified", len(validate(rows, cases=cases)), "client and request combinations")
        return
    if not args.hosts or any(h not in HOSTS for h in args.hosts):
        p.error("select installed clients from " + ", ".join(HOSTS))
    if not args.out.resolve().is_relative_to(Path("runs").resolve()):
        p.error("choose a new file in runs/ or resume a client trial")
    cli = shutil.which(args.cli)
    if not cli:
        p.error("missing CLI")
    cli = str(Path(cli).absolute())
    require(
        subprocess.check_output([cli, "--version"], text=True, timeout=90).strip()
        == f"glyphwire {VERSION}",
        "expected installed CLI version",
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    seen = validate(rows, False, cases=cases)
    failures = []
    for host in args.hosts:
        for mode in args.mode or cases:
            if (host, mode) in seen:
                continue
            print("checking", host, mode, flush=True)
            try:
                entry = run_client(BindingCheck(host, mode), cli)
                validate([entry], False, cases=cases)
            except Exception as exc:
                detail = str(exc) if type(exc) is ValueError else type(exc).__name__
                print("failed", host, mode, detail[:90], flush=True)
                failures.append((host, mode))
                continue
            with args.out.open("a", encoding="utf-8") as stream:
                stream.write(dump(entry) + "\n")
            seen.add((host, mode))
    if failures:
        raise SystemExit(f"incomplete checks {failures}")
    print("BINDINGS_OK", len(seen))


if __name__ == "__main__":
    main()
