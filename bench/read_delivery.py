"""Exercise a fixed, empty-argument read through real CLIs and a scripted local provider."""

import argparse
import json
import shutil
from pathlib import Path

from glyphwire import ReadContract
from glyphwire._json import dump
from glyphwire.read_server import NAME

from .delivery import HOSTS, dumps, offered, require, result, run_client

FIXTURES = Path(__file__).resolve().parents[1] / "examples"
MODES = ("answer", "missing", "changed")
MARK = "internal_fixture_only_93742"


class ReadCheck:
    op = NAME
    prompt = "Call the glyphwire verified_read tool once with no parameters and report its status."
    rows = 3

    def __init__(self, host, mode):
        require(host in HOSTS and mode in MODES, "unknown read probe")
        self.host = host
        self.mode = mode
        self.final = {"answer": "VALUE", "missing": "ABSENT", "changed": "HOLD"}[mode]
        self.expected = dump(
            {
                "answer": {"status": "answer", "value": "linux"},
                "missing": {"status": "missing"},
                "changed": {"status": "defer", "reason": "receipt"},
            }[mode]
        )
        self.stats = {}
        self.error = None
        self.n = 0

    def files(self, project):
        source = json.loads((FIXTURES / "read-delivery.json").read_text())
        spec = json.loads((FIXTURES / "read-contract.json").read_text())
        source["rows"][0]["internal"] = MARK
        if self.mode == "missing":
            spec["query"]["where"]["state"] = "skipped"
        receipt = ReadContract(spec).receipt(source)
        if self.mode == "changed":
            # A value changed without losing an ID. No answer should leave the tool.
            for row in source["rows"]:
                row["state"] = "passed"
        events = project / "work items.json"
        policy = project / "read contract.json"
        events.write_text(dump(source))
        policy.write_text(dump(spec))
        return ["--reads", str(events), "--contract", str(policy), "--expect", receipt]

    def receive(self, msg):
        require(self.host == "gemini" or msg["stream"] is True, "expected streaming provider")
        raw = dumps(msg)
        require(MARK not in raw, "original record leaked")
        if self.host == "opencode" and not msg.get("tools"):
            require(
                "auxiliary_probe" not in self.stats
                and self.prompt in raw
                and dumps(self.expected)[1:-1] not in raw,
                "unexpected auxiliary request",
            )
            self.stats["auxiliary_probe"] = True
            return "auxiliary"
        require(self.n < 2, "unexpected request")
        if self.n == 0:
            require(self.prompt in raw and offered(self.host, msg, self.op), "read tool missing")
            require(dumps(self.expected)[1:-1] not in raw, "answer present before tool call")
        else:
            texts = result(self.host, msg, self.op)
            require(
                texts.count(self.expected) == 1 and raw.count(dumps(self.expected)[1:-1]) == 1,
                f"Expected one exact reply, saw {texts.count(self.expected)} in {len(texts)} text blocks and {raw.count(dumps(self.expected)[1:-1])} overall",
            )
            self.stats.update(
                status=json.loads(self.expected)["status"],
                exact=True,
                raw_marker_absent=True,
                other_blocks=len(texts) - 1,
            )
        self.n += 1
        return self.n == 2


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("hosts", choices=HOSTS, nargs="+")
    p.add_argument("--cli", default="glyphwire")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--mode", action="append", choices=MODES)
    args = p.parse_args()
    cli = shutil.which(args.cli)
    if not cli:
        p.error("install the CLI first")
    cli = str(Path(cli).absolute())
    args.out.parent.mkdir(exist_ok=True, parents=True)
    seen = set()
    if args.out.exists():
        for line in args.out.read_text().splitlines():
            entry = json.loads(line)
            if not entry["exact"] or entry["model_calls"] or not entry["raw_marker_absent"]:
                raise ValueError("invalid observation")
            seen.add((entry["host"], entry["mode"]))
    errors = []
    for host in args.hosts:
        for mode in args.mode or MODES:
            if (host, mode) in seen:
                continue
            print(host, mode, flush=True)
            try:
                entry = run_client(ReadCheck(host, mode), cli)
            except Exception as exc:
                # Do not print environment, raw command lines or tool requests.
                detail = str(exc) if type(exc) is ValueError else type(exc).__name__
                print("failed", host, mode, detail[:100], flush=True)
                errors.append((host, mode))
                continue
            with args.out.open("a", encoding="utf-8") as stream:
                stream.write(dump(entry) + "\n")
            print(host, mode, "exact", entry["requests"], flush=True)
    if errors:
        raise SystemExit(f"failed read probes: {errors}")
    print("READ_DELIVERY_OK", flush=True)


if __name__ == "__main__":
    main()
