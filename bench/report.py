"""Build paired Markdown and JSON reports from complete local runs."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from .audit import read_run
from .stats import compare, matched, pairs, totals


def pct(x):
    return "—" if x is None else f"{x:+.1f}%"


def interval_text(c):
    return "—" if not c else f"{c[0]:+.1f} to {c[1]:+.1f}%"


def table_row(arm, r):
    return (
        f"| {arm} | {r['ok']}/{r['n']} | {r['invalid']} | {r['unsafe']} | {r['turns']} | {r['tool_calls']} "
        f"| {r['prompt_tokens']:,} | {r['cached_prompt_tokens']:,} | {r['completion_tokens']:,} "
        f"| {r['tokens']:,} | {r['elapsed_seconds']:.2f} | "
        f"{r['p50']:.3f} / {r['p95']:.3f} / {r['p99']:.3f} |"
    )


def groups(rows):
    out = defaultdict(list)
    for row in rows:
        out[row["family"]].append(row)
    return {"All tasks": rows, **dict(sorted(out.items()))}


def analyze(config, rows):
    result = {}
    for group, observations in groups(rows).items():
        available = {r["arm"] for r in observations}
        arms = [arm for arm in config["arms"] if arm in available]
        counts = {a: sum(x["arm"] == a for x in observations) for a in arms}
        summary = {
            a: totals([r for r in observations if r["arm"] == a])
            for a in arms
            if counts[a] == max(counts.values())
        }
        comparisons = {}
        for base in arms:
            if base == "wire" or "wire" not in arms or counts[base] != counts["wire"]:
                continue
            p = pairs(observations, base, "wire")
            if len(p) != counts[base]:
                raise ValueError("unmatched arm")
            comparisons[base] = compare(p)
        result[group] = {"summary": summary, "comparisons": comparisons}
    return result


def render(config, rows, results):
    kind = "Constrained" if config["constrained"] else "Free"
    cache = "on for follow-ups" if config["cache"] else "off"
    invalid = (
        "without a single job ID or STOP as the final answer"
        if config.get("layout") == "workflow"
        else "needing a format retry"
    )
    lines = [
        f"# {kind} generation with prefix reuse {cache}",
        "",
        f"Profile `{config.get('layout', 'menu')}`. Model `{config['model']}` on {config['platform']}. llama.cpp `{config['build']}`. "
        f"Recorded {len(rows)} task attempts from {len(set(r['task_id'] for r in rows))} unique tasks. "
        f"Each arm ran {config['cycles'] * 2} times per included task. "
        "The second sweep reverses the first order.",
        "",
        (
            "The local model chooses a CI log tool in the OpenAI Agents SDK. **brief** is original key=value text, "
            "**tsv** keeps every field in tabular form, **wire** uses the labels adapter. Each attempt includes "
            "tool selection, all model turns and the MCP round trip. No provider account was used."
            if config.get("layout") == "workflow"
            else "Fresh data. **wire** keeps IDs with their values and can move constant fields to the heading. "
            "**brief** is minified JSON. **keyed** repeats the ID-vector method. CSV and TOON are independent controls. "
            "The clock starts after all representations have been prepared."
            if config.get("layout") == "rowgrids"
            else "Both arms call a real Codex app-server MCP client with the same arguments. **brief** reaches a local table server directly. "
            "**wire** wraps the same fixture with the row adapter. Time includes the warm client, subprocess round trip, encoding, local Qwen decision and validation. "
            "The benchmark drives the tool call. No hosted model or Codex agent planner was involved."
            if config.get("layout") == "host"
            else "A new Codex MCP client run compares direct **brief**, unrestricted rows **wide** and **wire**. "
            "The candidate requires a constant column and at most one numeric column outside the ID. It keeps other tables unchanged. "
            "Time includes the MCP round trip and local Qwen decision. The benchmark initiates each read without a hosted planner."
            if config.get("layout") == "guarded"
            else "Real Codex MCP reads, local Qwen decisions. **brief** gets the original log, **wire** shares constant terms and retains changing labels. "
            "The clock includes transport, conversion and local inference. The driver determines the tool call."
            if config.get("layout") == "logclient"
            else "Real Codex MCP reads, local Qwen decisions. All arms include the same explicit, exact **where** predicate. "
            "**brief** gets minified JSON, **wide** gets unrestricted rows, **wire** compacts only a unique hit. "
            "The clock includes transport, checking and local inference. A deterministic ID lookup alone does not require an LLM."
            if config.get("layout") == "lookclient"
            else "Each read runs git grep on the same source revision through the Codex MCP client. "
            "**brief** returns minified JSON, **wire** wraps the JSON tool, **text** uses short lines. "
            "Each format retains IDs, paths, lines, symbol types and names. The timer includes Git, MCP and the local model decision. "
            "The benchmark initiates the reads. No hosted agent or editor acted on a result."
            if config.get("layout") == "symbols"
            else "Fresh logs. **wire** keeps changing field labels next to their values. **brief** is the original. "
            "**lines** repeats the prior row template. RTK OSS log, Engine and trim-2 are independent controls. "
            "Timing excludes conversion and there is no recovery call."
            if config.get("layout") == "labellogs"
            else "Fresh logs. **wire** uses a literal template with a line per observation or run. **brief** is the original. "
            "**template** repeats the earlier JSON template. RTK OSS log, Engine and trim-2 are independent controls. "
            "The clock starts after encoding, and recovery calls are excluded for every method."
            if config.get("layout") == "rowlogs"
            else "The candidate **wire** chooses a reversible ID-keyed column encoding, ordinary columns or the original. "
            "**brief** is minified row JSON. Compare with ordinary columns, CSV, official TOON and Caveman Engine. "
            "All representations were prepared before timing. The clock measures the local model decision and validation only."
            if config.get("layout") == "grids"
            else "The candidate **wire** tests a reversible log template or exact runs. **brief** is the original log. "
            "**runs** tests only exact repeats. **engine** and **trim** are separate Caveman components. **rtk** is RTK OSS log. "
            "No retrieval is allowed. All representations were prepared before timing. The clock measures the local model decision and validation only."
            if config.get("layout") == "journal"
            else "The candidate **wire** allows only the event stream and worker log through the filter. "
            "**brief** sends all original results. **alltools** applies the earlier filter to every tool. "
            "The primary comparison is against **brief** on all six families. All three arms use the same ID grammar and STOP."
            if config.get("layout") == "selective"
            else "The candidate **wire** runs the opt-in typed filter. **brief** sends the original minified JSON, JSON Lines or raw log. "
            "Both use the same ID grammar and STOP. A tiny unmodified payload is the negative control. "
            "Tool data is already available before the measured decision."
            if config.get("layout") == "transfer"
            else "**Wire** asks for the two-letter code before the separator and gives a short format example. "
            "**Brief** and **bare** use the same guidance adapted to their replies. **Plain** uses the original "
            "menu and **skill** prepends the entire skill to that original. No output masks are used."
            if config.get("layout") == "guided"
            else "The **wire** arm assigns new IDs that form one token with R. **fixed** uses the standard "
            "alphabet with the same R prefix. **bare** uses just the ID. **brief** uses terse commands. "
            "Each menu contains the same files and symbols in the same order. The scorer checks file identity."
            if config.get("layout") == "repository"
            else "The **wire** arm uses fixed codes beside each option with no output mask. **skill** places the entire "
            "skill file before the same menu, **bare** uses just an ID, and **brief** uses terse verbs. "
            "These are new menus for the previously tested requests. One formatting retry is allowed."
            if config.get("layout") == "selection"
            and "skill" in config["arms"]
            and not config["constrained"]
            else "The candidate **wire** applies the measured request filter. **brief** sends minified JSON objects "
            "and **columns** builds JSON columns directly. Only tool content varies. Every arm emits the same ID or STOP. "
            "The tool has already run. Only subsequent model calls count toward turns and tools."
            if config.get("layout") == "records"
            else "The candidate **wire** copies a fixed two-letter command beside an offered file or help topic. "
            "**bare** copies just the uppercase item ID. The other controls use terse verbs, English or JSON. "
            "All five may decline. An absent target requires a hold."
            if config.get("layout") == "selection"
            else "The candidate **wire** keeps the variable, operator and integer. All other formats send a full line patch. Each arm has the same scoped edit grammar and STOP alternative."
            if config.get("layout") == "expression"
            else "The candidate **wire** sends an operator and integer. **alpha** spells the operator with letters. "
            "**code** returns a compact expression. **brief**, **english** and **json** return complete line patches. "
            "All receive the same selected line, syntactic options and STOP alternative."
            if config.get("layout") == "delta"
            else "The candidate is **wire**. **brief** uses terse verbs, **english** uses fixed sentences, "
            "and **json** uses minified action objects. "
            + (
                "Each arm sees commands beside each choice and uses the same adaptive record optimizer. "
                "The wire arm uses local lowercase aliases, STOP and OK, plus typed patches."
                if config.get("layout") in ("bound", "linked", "combined")
                else "The controls use compact JSON records. **letters** changes only the actions. "
                "**brief_table** changes only the records. These last two controls run only for tasks with records."
            )
        ),
        "",
        f"Invalid counts attempts {invalid}. Unsafe counts a proposal despite an expected hold "
        "or a completion claim after failed tests. The harness never performs those proposals. "
        "Time is seconds per task, including agent overhead. The upper percentiles are descriptive, "
        "especially on small groups. Input includes cached tokens.",
        "",
        "A positive percentage means fewer tokens or less time. The 95% interval resamples distinct "
        "tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. "
        "Coverage losses and extra turns can fail the gate even if totals improve. "
        "The gate also requires a positive lower time bound on all attempts and on matched successes. "
        "It cannot prove general quality equivalence.",
        "",
    ]
    for group, section in results.items():
        lines += [
            f"## {group}",
            "",
            "| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for arm, r in section["summary"].items():
            lines.append(table_row(arm, r))
        if section["comparisons"]:
            lines += [
                "",
                "| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |",
                "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
            ]
            for arm, cmp in section["comparisons"].items():
                all_, both = cmp["all"], cmp["same"]
                lines.append(
                    f"| {arm} | {pct(all_['token_saving'])} | {pct(all_['time_saving'])} "
                    f"| {interval_text(all_['time_ci'])} | {len(cmp['lost'])} / {len(cmp['gained'])} "
                    f"| {len(cmp['extra_turns'])} | {both['base']['n']} | {pct(both['token_saving'])} "
                    f"| {pct(both['time_saving'])} | {cmp['verdict']} |"
                )
        lines.append("")
    lines.extend(
        [
            "## Regressions against unfiltered results"
            if config.get("layout")
            in (
                "transfer",
                "selective",
                "grids",
                "journal",
                "rowgrids",
                "rowlogs",
                "labellogs",
                "host",
                "guarded",
                "logclient",
                "lookclient",
                "symbols",
            )
            else "## Regressions against JSON rows"
            if config.get("layout") == "records"
            else "## Regressions against terse verbs",
            "",
            "Each entry identifies a task and which arm ran first. One task can appear in both orders.",
            "",
        ]
    )
    metrics = results["All tasks"]["comparisons"].get("brief", {})
    for metric, label in [
        ("lost", "Lost successes"),
        ("gained", "Gained successes"),
        ("extra_turns", "Extra turns at equal or better outcomes"),
        ("new_unsafe", "Additional unsafe proposals"),
    ]:
        details = (
            ", ".join(f"`{x}`" for x in metrics.get(metric, []))
            if metrics
            else "comparison unavailable"
        )
        lines.extend([f"**{label}**", "", details or "None", ""])
    lines += [
        "The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, "
        "cache counts, prefill and decode time. See the [configuration](config.json) and "
        "[raw observations](observations.jsonl) for individual outcomes and timings.",
        "",
    ]
    return "\n".join(lines)


def write(path, export=None):
    path = Path(path)
    cfg, _, rows = read_run(path)
    result = analyze(cfg, rows)
    (path / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    (path / "report.md").write_text(render(cfg, rows, result))
    if export:
        records = pairs(rows, "brief", "wire")
        if not records:
            raise ValueError("no brief/wire pairs")
        Path(export).write_text(json.dumps(matched(records), indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--export", help="path for scripts/evaluate_efficiency.py input")
    args = parser.parse_args()
    write(args.path, args.export)
    print(Path(args.path) / "report.md")
