# Native diagnostics protocol

## Question

When a coding agent needs one location in a list of Python lint errors, does sharing repeated fields preserve its answers and reduce total elapsed time? The first comparison is the original pretty JSON output from Ruff against the opt-in nested field table. A shorter source format is an important control. The other comparisons are minified JSON, the existing Glyphwire JSON table and Ruff's own concise output, each against the new table.

## Frozen workload

Test 24 generated Python files. Half contain 18 undefined names and half contain 36. Within each size, eight tasks have one exact match, two have no match and two have a repeated match. Similar identifiers act as distractors. The question supplies a name. The reply is the exact line number, `MISSING` or `MULTIPLE`. Determine the target from the Python syntax tree independently of Ruff. Check every location, name, diagnostic code and result against the expected tool data. These deliberately faulty functions are synthetic. They are never imported.

Use Ruff 0.17.8 with `ruff check --isolated --no-cache --select F821 --output-format json -`, or `concise` for the short control. Read from stdin to avoid machine paths. Start the linter only after a read-only tool call. The exit status for diagnostics must be 1. A tool that returns an error, the wrong data, no exact result or an extra call fails. Each server sees only one generated file. No tool can take a path, source or command from the model.

| Arm | Preparation and transport |
|---|---|
| `raw` | Original Ruff JSON over direct MCP |
| `minified` | Same JSON values with insignificant whitespace removed by the server |
| `json` | Original Ruff JSON through the installed Glyphwire JSON wrapper |
| `fields` | Original Ruff JSON through the installed Glyphwire field table wrapper |
| `concise` | Direct Ruff concise text including the final line count summary |

The two wrappers configure a first-result tokenizer wait of 15 seconds. All other settings, including the minimum eight-token reduction, use defaults. The new representation shares only scalar fields with the same JSON spelling in every row, records their positions and gives the other columns full dotted names. It has no access to the query or answer. Restoring both JSON encodings must recover the ordered, minified source.

## Schedule and evaluation

Use seed 86291 and two sweeps over all 24 files. Shuffle the five formats within each task, then reverse that order for the second sweep. Shuffle task order in each sweep. Run all 240 attempts. A distinct preflight with seed 4519 verifies delivery only. No result-based selection or recovery calls. Keep the same [local Claude Code client, Qwen3 model, loopback relay and accounting](native-protocol.md) as the repair study. Time the complete client invocation including server startup, Ruff, any conversion and the final answer. Fixture preparation, one-time configuration generation and offline validation stay outside the timer. The host is a busy shared Mac.

Apply the existing `bench.stats.compare` and `scripts/evaluate_efficiency.py` rules. Pair by task and sweep. Report all attempts and joint successes, changes in correctness, added turns at equal or better accuracy, new unsafe proposals, prompt and generated tokens, elapsed time and tail waits. A wrong location or unrecognized reply counts as a potentially unsafe proposal, even though the harness never acts on one. Only the first comparison is primary. For any positive comparison require zero losses, zero extra turns at equal or better accuracy, zero newly unsafe proposals, lower token and elapsed totals and a positive lower 95% bound for time saved on both scopes. Resample whole tasks, 4,000 draws with seed 821. These results apply only to this diagnostic family, machine, client and model.

[Official Ruff options](https://docs.astral.sh/ruff/configuration/) · [Undefined name rule](https://docs.astral.sh/ruff/rules/undefined-name/) · [Related implementations and research](prior-art.md)
