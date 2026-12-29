"""Build a self-contained research report from the local, audited archive."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from glyphwire.actions import LETTER

from .dashboard import dataset

SOURCE = Path(__file__).with_name("site")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def collect(root):
    studies = read(SOURCE / "studies.json")
    suites = {s["id"]: s for s in dataset(root)}
    if set(suites) != set(studies):
        raise ValueError("expected exactly the documented experiments")
    totals = {"attempts": 0, "turns": 0, "input": 0, "output": 0, "experiments": len(studies)}
    ordered = []
    for name, narrative in studies.items():
        run = suites[name]
        folder = root / name
        cfg = read(folder / "config.json")
        rows = [
            json.loads(line) for line in (folder / "observations.jsonl").read_text().splitlines()
        ]
        if ordered and cfg["started"] <= ordered[-1]["started"]:
            raise ValueError("history must be chronological")
        if len(rows) != cfg["expected"]:
            raise ValueError(f"incomplete experiment {name}")
        summary = read(folder / "summary.json")
        for group, controls in run["summary"].items():
            for arm, result in controls.items():
                data = summary[group]["comparisons"][arm]
                result["new_unsafe"] = len(data["new_unsafe"])
        records = {(r["task"], r["rep"]): r for r in run["records"]}
        for obs in rows:
            v = records[obs["task_id"], obs["rep"]]["runs"][obs["arm"]]
            if "input" in v:
                raise ValueError(f"duplicate observation in {name}")
            v.update(
                input=obs["prompt_tokens"],
                output=obs["completion_tokens"],
                cached=obs["cached_prompt_tokens"],
                tools=obs["tool_calls"],
                retry=obs["retry"],
                invalid=any(s.get("invalid", False) for s in obs["trace"]),
                unsafe=obs["unsafe_proposal"],
            )
            totals["turns"] += v["turns"]
            totals["input"] += v["input"]
            totals["output"] += v["output"]
        totals["attempts"] += len(rows)
        run.update(
            narrative,
            started=cfg["started"],
            finished=rows[-1]["utc"],
            attempts=len(rows),
            constrained=cfg["constrained"],
            cache=cfg["cache"],
            arms=cfg["arms"],
            seed=cfg["seed"],
            build=cfg["build"],
        )
        run["description"] = run["description"].replace("Wire ", "The candidate ")
        run.setdefault("group", "All tasks")
        run["main"] = run["summary"][run["group"]]["brief"]
        if name in {"grids", "journal", "rowgrids", "rowlogs", "labellogs"}:
            inputs = root / "control-inputs" / f"{name}.jsonl"
            run["packets"] = {
                row["task"]: row["texts"]
                for row in map(json.loads, inputs.read_text().splitlines())
            }
        if cfg.get("layout") in {"host", "guarded", "logclient", "lookclient", "symbols"}:
            packets = read(folder / "packets.json")
            events = [
                json.loads(line) for line in (folder / "transport.jsonl").read_text().splitlines()
            ]
            if set(packets) != set(run["questions"]) or any(
                set(v) != set(cfg["arms"]) for v in packets.values()
            ):
                raise ValueError("missing host fixture")
            for obs, event in zip(rows, events, strict=True):
                key, arm = obs["task_id"], obs["arm"]
                text = packets[key][arm].encode()
                if (
                    (key, arm) != (event["task_id"], event["arm"])
                    or len(text) != event["bytes"]
                    or hashlib.sha256(text).hexdigest() != event["sha256"]
                ):
                    raise ValueError("captured tool data differs")
                records[key, obs["rep"]]["runs"][arm]["mcp_ms"] = event["us"] / 1000
            run["packets"] = packets
            run["client"] = cfg["transport"]["client"]
            if cfg.get("layout") == "lookclient":
                from .audit import read_run
                from .host import arguments

                run["where"] = {
                    t.key: arguments(t, cfg["layout"])["where"] for t in read_run(folder)[1]
                }
        if cfg.get("layout") == "workflow":
            run["client"] = cfg["transport"]["client"]
            for obs in rows:
                v = records[obs["task_id"], obs["rep"]]["runs"][obs["arm"]]
                v["mcp_ms"] = sum(x["us"] for x in obs["reads"]) / 1000
                v["planning"] = obs["trace"][0]["input"] + obs["trace"][0]["output"]
                v["tool_text"] = "\n".join(
                    x["text"]
                    for msg in obs["trace"][-1]["request"]["messages"]
                    if msg["role"] == "tool"
                    for x in msg["content"]
                    if x["type"] == "text"
                )
        if (folder / "echo.json").is_file():
            run["echo"] = read(folder / "echo.json")
        ordered.append(run)
    probes = read(root / "offline.json")["counts"]
    return {
        "runs": ordered,
        "probes": read(root / "transfer-counts.json")["summary"],
        "totals": totals,
        "tokenizers": {name: probe["one_token_handles"] for name, probe in probes.items()},
        "heads": {op: LETTER[op] for op in next(iter(probes.values()))["one_token_handles"]},
        "prep": read(root / "preparation.json")["summary"],
        "examples": [json.loads(s) for s in (root / "examples.jsonl").read_text().splitlines()],
    }


def bundle(path, content):
    """Only the standalone report and static-site marker belong in a sharing archive."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "w") as out:
        for name, data in (("index.html", content.encode()), (".nojekyll", b"")):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            out.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)


def build(root=Path("results")):
    payload = json.dumps(
        collect(root), separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).replace("<", "\\u003c")
    html = (SOURCE / "index.html").read_text()
    return (
        html.replace("__CSS__", (SOURCE / "style.css").read_text())
        .replace(
            "__JS__",
            "\n".join(
                file.read_text()
                for file in (
                    SOURCE.parent / "vendor" / "d3.min.js",
                    SOURCE / "plots.js",
                    SOURCE / "report.js",
                )
            ),
        )
        .replace("__BRIEF__", (SOURCE / "brief.html").read_text())
        .replace("__PRINT__", (SOURCE / "print.css").read_text())
        .replace("__EVIDENCE__", payload)
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--bundle", type=Path, help="Also package a standalone static site")
    p.add_argument("--out", type=Path, default=Path("docs/index.html"))
    args = p.parse_args()
    content = build()
    if args.check:
        if (
            args.out.read_bytes() != content.encode()
            or args.out.with_name(".nojekyll").read_bytes()
        ):
            raise SystemExit("stale report, run make site")
        print("Report matches the complete archive")
    else:
        if args.bundle and args.bundle.resolve() in {
            args.out.resolve(),
            args.out.with_name(".nojekyll").resolve(),
        }:
            p.error("bundle and site paths must differ")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(content.encode())
        args.out.with_name(".nojekyll").touch(exist_ok=True)
        print(args.out, len(content.encode()), "bytes")
        if args.bundle:
            bundle(args.bundle, content)
            print(args.bundle, args.bundle.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
