"""Collect fresh local trials in an empty runs directory without changing the public evidence."""

import argparse
from pathlib import Path

from . import read_paired_report, read_paired_run, read_report, read_run
from .local import Local


class StartupClient(Local):
    def request(self, path, payload=None):
        result = super().request(path, payload)
        if path == "/props":
            # File verification can outlive the server's idle HTTP timeout.
            # Start a fresh connection before any alphabet checks or model calls.
            self.client.close()
        return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trial", choices=(*read_run.PROFILES, "pairs"))
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--resume", action="store_true")
    args = p.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(Path("runs").resolve()) or out == Path("runs").resolve():
        p.error("choose a directory under runs/")
    trial = out / args.trial
    if not args.resume and trial.exists():
        p.error("use --resume for this trial or choose a fresh destination")
    if args.resume and not trial.is_dir():
        p.error("no trial to resume")
    if args.trial == "pairs":
        read_paired_report.OUT = read_paired_run.OUT = trial
        read_paired_run.run()
        data = read_paired_report.analyze()
    else:
        read_report.ROOT = read_run.ROOT = out
        read_run.Local = StartupClient
        read_run.run(args.trial, False)
        data = read_report.analyze(args.trial)
    import json

    path = trial / "report.json"
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    print(path)


if __name__ == "__main__":
    main()
