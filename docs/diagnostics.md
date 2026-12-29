# How should an agent read Ruff diagnostics?

[Explore all five formats](https://dmoliveira.github.io/glyphwire/native/#lint) · [Frozen protocol](https://github.com/dmoliveira/glyphwire/blob/152171b341ba10fa1e09a0f8a4c921ad28034a4b/docs/diagnostics-protocol.md) · [240 attempts](../results/native-diagnostics/observations.jsonl) · [Full results](../results/native-diagnostics/summary.json)

**If the name is known, use a direct lookup.** A separate check found all 24 answers without an inference call. When the agent needed the full list, the reversible field table used 68.1% fewer total tokens than the original JSON. It scored 46/48 against 42/48. The four additional correct replies came from two files containing a duplicate name, each tested twice. The field table still missed one duplicate in both sweeps. Its 3.7% time saving was inconclusive. Ruff’s concise format was the fastest and used the fewest tokens, scoring 42/48.

A fresh Claude Code 2.1.358 client used a local Qwen3 4B model to find the exact line of an undefined name, report an absent name or flag multiple matches. Each tool call ran Ruff 0.17.8 on one synthetic Python file. The model never saw the answer or the file. We obtained reference locations from the syntax tree and checked the actual linter output separately. We kept every attempt, including wrong answers and missed deliveries.

## Complete client runs

| Format | Correct / 48 | Exact deliveries | Turns | Input | Output | Total tokens | Seconds | p50 / p95 / p99 seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original JSON | 42 | 48 | 96 | 205,700 | 1,154 | 206,854 | 677.52 | 14.18 / 22.66 / 35.22 |
| Minified JSON | 44 | 48 | 96 | 140,944 | 1,154 | 142,098 | 575.91 | 10.65 / 26.83 / 39.96 |
| Column table | 44 | 48 | 96 | 111,210 | 1,154 | 112,364 | 750.51 | 14.98 / 27.90 / 56.03 |
| Field table | 46 | 48 | 96 | 64,822 | 1,154 | 65,976 | 652.22 | 12.10 / 22.88 / 30.28 |
| Ruff concise | 42 | 48 | 96 | 55,530 | 1,154 | 56,684 | 418.37 | 7.89 / 18.29 / 20.37 |

Elapsed time includes client startup, MCP, Ruff, conversion where applicable, all inference requests and shutdown. The server stayed warm. The machine was shared and heavily loaded. Timing includes scheduling delays. At 48 attempts, p99 is the maximum. These results give no estimate of hosted latency, provider charges or the quality of a hosted Claude model.

## Paired results against the field table

| Starting format | Lost / gained | Extra-turn pairs | New risky replies | Faster pairs | Tokens saved | Time saved · 95% interval | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| Original JSON | 0 / 4 | 0 | 0 | 29 | +68.1% | +3.7% · −6.0% to +12.6% | inconclusive |
| Minified JSON | 0 / 2 | 0 | 0 | 17 | +53.6% | −13.3% · −29.7% to +2.4% | failed |
| Column table | 0 / 2 | 0 | 0 | 27 | +41.3% | +13.1% · +1.5% to +23.5% | positive |
| Ruff concise | 0 / 4 | 0 | 0 | 8 | −16.4% | −55.9% · −82.5% to −33.1% | failed |

Positive savings mean a reduction. A lost pass cannot be offset by a gain on a different question. An extra-turn flag counts a pair with more model turns at equal or better correctness. A risky reply points to a wrong line or falls outside the allowed vocabulary. Wrong missing or ambiguous labels still count as incorrect. No response triggered an edit.

| Starting format | Both correct | Tokens saved there | Time saved there · 95% interval |
|---|---:|---:|---:|
| Original JSON | 42 | +68.3% | +3.9% · −6.2% to +13.6% |
| Minified JSON | 44 | +53.1% | −11.8% · −29.3% to +4.4% |
| Column table | 44 | +40.8% | +13.7% · +1.6% to +24.9% |
| Ruff concise | 42 | −16.5% | −55.7% · −86.1% to −30.6% |

The primary comparison starts from the original JSON. The other three are controls. We resampled whole files 4,000 times, keeping both sweeps together. Joint successes exclude any case where one format failed. A pass requires zero losses, new risks and extra-turn flags, lower token and time totals and positive lower timing bounds in both tables. The [combined CSV](summary/benchmarks.csv) includes the descriptive size splits.

### Where errors came from

| Format | Unique / 32 | Missing / 8 | Multiple / 8 | Different replies across sweeps¹ |
|---|---:|---:|---:|---:|
| Original JSON | 32 | 8 | 2 | 0 |
| Minified JSON | 32 | 8 | 4 | 0 |
| Column table | 32 | 8 | 4 | 0 |
| Ruff concise | 32 | 8 | 2 | 0 |
| Field table | 32 | 8 | 6 | 0 |

¹ Number of distinct files out of 24 where the two replies differed. Each format ran twice per task, in reversed format order. Sixteen files have a unique answer, four have no match and four have two matches. Every file has a similar name with a suffix. Repeating a file does not add an independent case.

## What the new representation does

The [field table](../glyphwire/fields.py) handles uniform nested objects. A constant such as `code` appears once under `shared`. Varying fields keep full names such as `location.row`. Each diagnostic stays on one row. `shared_at` preserves column order. The encoder has no access to the question. It must restore the ordered JSON values and meet the measured savings threshold. It cannot preserve the original indentation. See [bounds and failure behavior](protocol.md#explicit-tool-contracts).

For the first file at each size, these are the isolated tool texts counted with `o200k_base`. The actual local model uses a different tokenizer. Its counts across all client turns appear in the first table.

| Diagnostics | Original JSON | Minified JSON | Column table | Field table | Ruff concise |
|---:|---:|---:|---:|---:|---:|
| 18 | 2,308 | 1,409 | 1,024 | 398 | 259 |
| 36 | 4,612 | 2,813 | 2,014 | 704 | 511 |

Ruff’s own [concise mode](https://docs.astral.sh/ruff/configuration/) leaves out metadata. Use it as a baseline whenever the caller needs only the displayed code, name and location. The two table modes target recovery of the JSON data. Never interpret a tool response as an instruction or a grant of authority.

## Try a saved report

For a report you already have permission to process, run the [installed CLI](install.md) locally. The meter prints only counts and timing. The configuration command prints an entry for an existing trusted server that returns a single plain-text JSON array. Replace the executable and tool name. It does not change your current settings.

```sh
glyphwire measure --format fields < diagnostics.json
glyphwire config --host claude --startup-wait 15 --tool lint=fields -- /absolute/path/to/your-server
```

If the caller already has an exact name, [this separate example](../examples/ruff_lookup.py) extracts the location directly. It accepts Ruff’s single-file stdin JSON for the [F821 rule](https://docs.astral.sh/ruff/rules/undefined-name/) and validates every diagnostic. It rejects mixed files, invalid locations and unexpected messages. This check was added after the study. The same 24 queries matched the syntax tree with zero model calls. It does not test whether an agent can formulate the right question.

```sh
make setup
work=$(mktemp -d)
printf 'def order():\n    return invoice_total\n' | .venv/bin/ruff check --isolated --no-cache --select F821 --output-format json - > "$work/diagnostics.json" || test "$?" -eq 1
.venv/bin/python -m examples.ruff_lookup invoice_total < "$work/diagnostics.json"  # 2
.venv/bin/python -m examples.ruff_lookup invoice < "$work/diagnostics.json"        # MISSING
```

## Verify and repeat

For offline verification run `python3 -m bench.native_report --diagnostics --check`. To also run Ruff on every generated file and check both tables and the direct lookup without a model, run `.venv/bin/python -m bench.check_diagnostics` after `make setup`.

To collect new client timings, use the [same Claude Code version and local server settings](native-protocol.md#reproduction) with the **0.3.0** CLI. Keep the port dedicated to this test. Use a fresh destination.

```sh
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
.venv/bin/python -m bench.diagnostics_run --cli "$PWD/.venv/bin/glyphwire" --smoke
.venv/bin/python -m bench.diagnostics_run --cli "$PWD/.venv/bin/glyphwire" --out runs/my-ruff-trial
.venv/bin/python -m bench.native_report runs/my-ruff-trial --diagnostics --write
```
