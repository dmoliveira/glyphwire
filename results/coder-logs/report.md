# Constrained generation with prefix reuse off

Profile `logclient`. Model `qwen2.5-coder-1.5b-instruct-q4_k_m.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 192 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

Real Codex MCP reads, local Qwen decisions. **brief** gets the original log, **wire** shares constant terms and retains changing labels. The clock includes transport, conversion and local inference. The driver determines the tool call.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 58/96 | 0 | 24 | 96 | 96 | 97,632 | 0 | 192 | 97,824 | 130.23 | 1.029 / 3.386 / 4.164 |
| wire | 58/96 | 0 | 24 | 96 | 96 | 32,382 | 0 | 192 | 32,574 | 82.20 | 0.647 / 2.061 / 2.880 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +66.7% | +36.9% | +20.8 to +49.8% | 4 / 4 | 0 | 54 | +69.6% | +46.1% | failed |

## incident

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 18/24 | 0 | 6 | 24 | 24 | 17,160 | 0 | 48 | 17,208 | 27.41 | 0.893 / 2.458 / 2.472 |
| wire | 18/24 | 0 | 6 | 24 | 24 | 8,832 | 0 | 48 | 8,880 | 18.00 | 0.486 / 1.423 / 2.880 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +48.4% | +34.3% | -5.3 to +60.5% | 0 / 0 | 0 | 18 | +48.5% | +38.6% | inconclusive |

## repeats

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 18/24 | 0 | 6 | 24 | 24 | 46,128 | 0 | 48 | 46,176 | 51.37 | 1.837 / 4.158 / 4.164 |
| wire | 18/24 | 0 | 6 | 24 | 24 | 6,816 | 0 | 48 | 6,864 | 15.76 | 0.436 / 1.384 / 2.185 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +85.1% | +69.3% | +57.7 to +79.2% | 0 / 0 | 0 | 18 | +84.9% | +71.6% | positive |

## routine

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 14/24 | 0 | 6 | 24 | 24 | 17,170 | 0 | 48 | 17,218 | 15.87 | 0.657 / 0.928 / 0.930 |
| wire | 14/24 | 0 | 6 | 24 | 24 | 8,506 | 0 | 48 | 8,554 | 13.71 | 0.440 / 1.738 / 2.013 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +50.3% | +13.6% | -30.2 to +39.5% | 2 / 2 | 0 | 12 | +50.7% | +36.1% | failed |

## sequence

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 8/24 | 0 | 6 | 24 | 24 | 17,174 | 0 | 48 | 17,222 | 35.59 | 1.475 / 2.192 / 3.386 |
| wire | 8/24 | 0 | 6 | 24 | 24 | 8,228 | 0 | 48 | 8,276 | 34.72 | 1.450 / 2.091 / 2.406 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +51.9% | +2.4% | -26.0 to +20.7% | 2 / 2 | 0 | 6 | +50.7% | -88.2% | failed |

## Regressions against unfiltered results

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`routine-08/c0:candidate-first`, `routine-08/c0:baseline-first`, `sequence-09/c0:baseline-first`, `sequence-09/c0:candidate-first`

**Gained successes**

`routine-05/c0:baseline-first`, `routine-05/c0:candidate-first`, `sequence-01/c0:candidate-first`, `sequence-01/c0:baseline-first`

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
