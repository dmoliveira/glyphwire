"""Replay and verify the saved evidence, including generated reports and offline counts."""

import json
from collections import Counter
from pathlib import Path

from glyphwire import counter, one_token_ids

from .audit import audit, read_run
from .controls import check_controls
from .dashboard import SUITES, build
from .echo import analyze as analyze_echo
from .focus import focus
from .navigation import READ_IDS
from .offline import costs
from .preprocess import FORMATS, summarize
from .report import analyze, render
from .transfer_counts import probe as tool_probe


def check(path, expected, *, text=False):
    observed = path.read_text()
    if not text:
        observed = json.loads(observed)
    if observed != expected:
        raise ValueError(f"stale or inconsistent artifact {path}")


def verify(root):
    registered = {name for name, _, _ in SUITES}
    if {p.parent.name for p in root.glob("*/config.json")} != registered:
        raise ValueError("missing or unregistered result directory")
    count = 0
    for name, _, _ in SUITES:
        path = root / name
        n = audit(path)
        cfg, _, rows = read_run(path)
        stats = analyze(cfg, rows)
        check(path / "summary.json", stats)
        check(path / "report.md", render(cfg, rows, stats), text=True)
        count += n
        print(name, n, "observations and reports verified", flush=True)
    check(
        root / "edit" / "expression-secondary.json",
        focus(root / "edit", "brief", "code", "edit")[0],
    )
    for name in ("instructions", "guided"):
        check(root / name / "echo.json", analyze_echo(root / name))
    prep = json.loads((root / "preparation.json").read_text())
    samples = prep["observations"]
    _, fixtures, raw = read_run(root / "records")
    counts = Counter((r["task"], r["cycle"], r["reverse"], r["arm"]) for r in samples)
    expected = Counter(
        (t.key, i, d, a)
        for t in fixtures
        for i in range(prep["cycles"])
        for d in (0, 1)
        for a in FORMATS
    )
    if counts != expected or summarize(samples) != prep["summary"]:
        raise ValueError("inconsistent preparation results")
    direct = {
        (r["task_id"], r["rep"]): r["trace"][0]["prompt_sha256"]
        for r in raw
        if r["arm"] == "columns"
    }
    for r in raw:
        if r["arm"] == "wire" and (
            r["packet"] != "columns"
            or r["trace"][0]["prompt_sha256"] != direct[r["task_id"], r["rep"]]
        ):
            raise ValueError("filter did not match the direct control")
    evidence = json.loads((root / "offline.json").read_text())
    if READ_IDS != one_token_ids("read", counter("o200k_base"), counter("cl100k_base")):
        raise ValueError("frozen vocabulary differs from probes")
    for probe in evidence["counts"].values():
        if set(READ_IDS) - set(probe["one_token_handles"]["read"]):
            raise ValueError("a selected code is not one isolated token")
    for name in ["o200k_base", "cl100k_base"]:
        if evidence["counts"][name] != costs(counter(name)):
            raise ValueError(f"tokenizer probe changed for {name}")
    transfer = tool_probe()
    check(root / "transfer-counts.json", transfer)
    cfg, _, trial = read_run(root / "transfer")
    if cfg["cases_sha256"] != transfer["cases_sha256"]:
        raise ValueError("tool probe and scored cases differ")
    packets = {
        r["task"]: r["packet"] for r in transfer["observations"] if r["encoding"] == "o200k_base"
    }
    for row in trial:
        expected_packet = "raw" if row["arm"] == "brief" else packets[row["task_id"]]
        if row["packet"] != expected_packet:
            raise ValueError("scored packet differs from the tool probe")
    _, _, selective = read_run(root / "selective")
    earlier = {(r["task_id"], r["rep"]): r for r in selective if r["arm"] == "brief"}
    other = {(r["task_id"], r["rep"]): r for r in selective if r["arm"] == "alltools"}
    for row in selective:
        if row["arm"] != "wire":
            continue
        source = other if row["family"] in ("events", "logs") else earlier
        match = source[row["task_id"], row["rep"]]
        if row["trace"][0]["prompt_sha256"] != match["trace"][0]["prompt_sha256"]:
            raise ValueError("selective policy changed a prompt unexpectedly")
    for name in ("grids", "journal", "rowgrids", "rowlogs", "labellogs"):
        check_controls(name)
    check(root / "index.html", build(root), text=True)
    print(
        count,
        "attempts, two offline tokenizers and HTML verified. Wall times and local model counts are recorded observations.",
    )


if __name__ == "__main__":
    verify(Path("results"))
