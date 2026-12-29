# Free generation with prefix reuse off

Profile `workflow`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 288 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The local model chooses a CI log tool in the OpenAI Agents SDK. **brief** is original key=value text, **tsv** keeps every field in tabular form, **wire** uses the labels adapter. Each attempt includes tool selection, all model turns and the MCP round trip. No provider account was used.

Invalid counts attempts without a single job ID or STOP as the final answer. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 96/96 | 0 | 0 | 192 | 96 | 109,298 | 0 | 2,448 | 111,746 | 418.36 | 4.034 / 7.026 / 11.296 |
| tsv | 86/96 | 4 | 0 | 192 | 96 | 94,080 | 0 | 2,448 | 96,528 | 406.72 | 4.118 / 6.493 / 11.976 |
| wire | 96/96 | 0 | 0 | 192 | 96 | 82,562 | 0 | 2,448 | 85,010 | 382.01 | 3.908 / 5.915 / 7.930 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +23.9% | +8.7% | +4.1 to +13.5% | 0 / 0 | 0 | 96 | +23.9% | +8.7% | positive |
| tsv | +11.9% | +6.1% | +0.2 to +11.7% | 0 / 10 | 0 | 86 | +12.2% | +4.1% | inconclusive |

## roundtrip

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 48/48 | 0 | 0 | 96 | 48 | 56,224 | 0 | 1,248 | 57,472 | 214.86 | 3.932 / 7.892 / 11.296 |
| tsv | 42/48 | 2 | 0 | 96 | 48 | 48,672 | 0 | 1,248 | 49,920 | 213.00 | 4.150 / 7.418 / 11.976 |
| wire | 48/48 | 0 | 0 | 96 | 48 | 41,860 | 0 | 1,248 | 43,108 | 190.11 | 3.908 / 5.915 / 7.930 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +25.0% | +11.5% | +5.3 to +18.2% | 0 / 0 | 0 | 48 | +25.0% | +11.5% | positive |
| tsv | +13.6% | +10.7% | +3.0 to +18.6% | 0 / 6 | 0 | 42 | +13.9% | +9.1% | positive |

## unit

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 48/48 | 0 | 0 | 96 | 48 | 53,074 | 0 | 1,200 | 54,274 | 203.50 | 4.034 / 6.143 / 7.716 |
| tsv | 44/48 | 2 | 0 | 96 | 48 | 45,408 | 0 | 1,200 | 46,608 | 193.72 | 3.986 / 5.263 / 6.983 |
| wire | 48/48 | 0 | 0 | 96 | 48 | 40,702 | 0 | 1,200 | 41,902 | 191.89 | 3.899 / 5.635 / 7.329 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +22.8% | +5.7% | -0.5 to +11.9% | 0 / 0 | 0 | 48 | +22.8% | +5.7% | inconclusive |
| tsv | +10.1% | +0.9% | -6.3 to +8.0% | 0 / 4 | 0 | 44 | +10.3% | -1.3% | failed |

## Regressions against terse verbs

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

None

**Gained successes**

None

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
