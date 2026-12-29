# Constrained generation with prefix reuse off

Profile `records`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 144 task attempts from 24 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The candidate **wire** applies the measured request filter. **brief** sends minified JSON objects and **columns** builds JSON columns directly. Only tool content varies. Every arm emits the same ID or STOP. The tool has already run. Only subsequent model calls count toward turns and tools.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 48/48 | 0 | 0 | 48 | 0 | 28,766 | 0 | 96 | 28,862 | 41.77 | 0.870 / 1.240 / 1.928 |
| columns | 48/48 | 0 | 0 | 48 | 0 | 17,750 | 0 | 96 | 17,846 | 32.44 | 0.623 / 1.162 / 1.425 |
| wire | 48/48 | 0 | 0 | 48 | 0 | 17,750 | 0 | 96 | 17,846 | 31.99 | 0.602 / 1.099 / 1.582 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +38.2% | +23.4% | +15.5 to +30.5% | 0 / 0 | 0 | 48 | +38.2% | +23.4% | positive |
| columns | +0.0% | +1.4% | -9.4 to +10.2% | 0 / 0 | 0 | 48 | +0.0% | +1.4% | failed |

## checks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 14,078 | 0 | 48 | 14,126 | 20.61 | 0.819 / 1.145 / 1.928 |
| columns | 24/24 | 0 | 0 | 24 | 0 | 9,518 | 0 | 48 | 9,566 | 17.16 | 0.647 / 1.162 / 1.425 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 9,518 | 0 | 48 | 9,566 | 18.21 | 0.715 / 1.193 / 1.582 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +32.3% | +11.7% | +1.3 to +20.8% | 0 / 0 | 0 | 24 | +32.3% | +11.7% | positive |
| columns | +0.0% | -6.1% | -23.0 to +7.2% | 0 / 0 | 0 | 24 | +0.0% | -6.1% | failed |

## offices

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 14,688 | 0 | 48 | 14,736 | 21.15 | 0.890 / 1.240 / 1.263 |
| columns | 24/24 | 0 | 0 | 24 | 0 | 8,232 | 0 | 48 | 8,280 | 15.28 | 0.591 / 0.915 / 1.227 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 8,232 | 0 | 48 | 8,280 | 13.78 | 0.557 / 0.775 / 0.951 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +43.8% | +34.9% | +27.5 to +41.0% | 0 / 0 | 0 | 24 | +43.8% | +34.9% | positive |
| columns | +0.0% | +9.8% | -0.0 to +18.8% | 0 / 0 | 0 | 24 | +0.0% | +9.8% | failed |

## Regressions against JSON rows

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
