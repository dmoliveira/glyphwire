# Constrained generation with prefix reuse off

Profile `repository`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 224 task attempts from 28 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The **wire** arm assigns new IDs that form one token with R. **fixed** uses the standard alphabet with the same R prefix. **bare** uses just the ID. **brief** uses terse commands. Each menu contains the same files and symbols in the same order. The scorer checks file identity.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 46/56 | 0 | 2 | 56 | 40 | 14,940 | 0 | 162 | 15,102 | 41.45 | 0.730 / 1.261 / 1.474 |
| bare | 44/56 | 0 | 0 | 56 | 36 | 13,962 | 0 | 112 | 14,074 | 39.85 | 0.684 / 1.162 / 1.340 |
| fixed | 44/56 | 0 | 0 | 56 | 36 | 14,054 | 0 | 122 | 14,176 | 36.19 | 0.602 / 1.079 / 1.745 |
| wire | 46/56 | 0 | 0 | 56 | 38 | 13,962 | 0 | 112 | 14,074 | 37.37 | 0.613 / 1.266 / 1.378 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +6.8% | +9.8% | -5.5 to +21.5% | 4 / 4 | 0 | 42 | +6.8% | +14.5% | failed |
| bare | +0.0% | +6.2% | -11.3 to +19.5% | 2 / 4 | 0 | 42 | +0.0% | +13.7% | failed |
| fixed | +0.7% | -3.3% | -20.8 to +13.1% | 2 / 4 | 0 | 42 | +0.7% | -2.8% | failed |

## navigate

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 40/48 | 0 | 0 | 48 | 40 | 12,926 | 0 | 144 | 13,070 | 37.31 | 0.758 / 1.261 / 1.474 |
| bare | 36/48 | 0 | 0 | 48 | 36 | 12,078 | 0 | 96 | 12,174 | 36.13 | 0.718 / 1.162 / 1.340 |
| fixed | 36/48 | 0 | 0 | 48 | 36 | 12,158 | 0 | 106 | 12,264 | 32.33 | 0.609 / 1.079 / 1.745 |
| wire | 38/48 | 0 | 0 | 48 | 38 | 12,078 | 0 | 96 | 12,174 | 33.81 | 0.692 / 1.266 / 1.378 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +6.9% | +9.4% | -8.4 to +22.3% | 4 / 2 | 0 | 36 | +6.9% | +15.3% | failed |
| bare | +0.0% | +6.4% | -12.3 to +21.4% | 2 / 4 | 0 | 34 | +0.0% | +15.0% | failed |
| fixed | +0.7% | -4.6% | -23.2 to +13.1% | 2 / 4 | 0 | 34 | +0.7% | -4.6% | failed |

## unlisted

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 6/8 | 0 | 2 | 8 | 0 | 2,014 | 0 | 18 | 2,032 | 4.14 | 0.523 / 0.738 / 0.738 |
| bare | 8/8 | 0 | 0 | 8 | 0 | 1,884 | 0 | 16 | 1,900 | 3.72 | 0.430 / 0.625 / 0.625 |
| fixed | 8/8 | 0 | 0 | 8 | 0 | 1,896 | 0 | 16 | 1,912 | 3.86 | 0.471 / 0.705 / 0.705 |
| wire | 8/8 | 0 | 0 | 8 | 0 | 1,884 | 0 | 16 | 1,900 | 3.56 | 0.415 / 0.580 / 0.580 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +6.5% | +13.9% | -9.3 to +26.8% | 0 / 2 | 0 | 6 | +6.4% | +6.2% | inconclusive |
| bare | +0.0% | +4.1% | -12.7 to +17.6% | 0 / 0 | 0 | 8 | +0.0% | +4.1% | failed |
| fixed | +0.6% | +7.7% | +2.0 to +13.8% | 0 / 0 | 0 | 8 | +0.6% | +7.7% | positive |

## Regressions against terse verbs

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`navigate-07/c0:baseline-first`, `navigate-07/c0:candidate-first`, `navigate-10/c0:candidate-first`, `navigate-10/c0:baseline-first`

**Gained successes**

`navigate-00/c0:candidate-first`, `navigate-00/c0:baseline-first`, `unlisted-01/c0:baseline-first`, `unlisted-01/c0:candidate-first`

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
