# Constrained generation with prefix reuse off

Profile `lookclient`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 288 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

Real Codex MCP reads, local Qwen decisions. All arms include the same explicit, exact **where** predicate. **brief** gets minified JSON, **wide** gets unrestricted rows, **wire** compacts only a unique hit. The clock includes transport, checking and local inference. A deterministic ID lookup alone does not require an LLM.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 96/96 | 0 | 0 | 96 | 96 | 71,568 | 0 | 192 | 71,760 | 119.00 | 1.199 / 2.086 / 2.368 |
| wide | 94/96 | 0 | 2 | 96 | 96 | 28,540 | 0 | 192 | 28,732 | 68.99 | 0.642 / 1.270 / 1.791 |
| wire | 96/96 | 0 | 0 | 96 | 96 | 39,028 | 0 | 192 | 39,220 | 84.71 | 0.760 / 1.590 / 2.549 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +45.3% | +28.8% | +21.0 to +35.9% | 0 / 0 | 0 | 96 | +45.3% | +28.8% | positive |
| wide | -36.5% | -22.8% | -36.0 to -11.4% | 0 / 2 | 0 | 94 | -31.6% | -19.5% | failed |

## builds

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 17,762 | 0 | 48 | 17,810 | 27.78 | 1.097 / 1.730 / 2.255 |
| wide | 22/24 | 0 | 2 | 24 | 24 | 4,916 | 0 | 48 | 4,964 | 14.16 | 0.581 / 0.841 / 0.992 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 8,142 | 0 | 48 | 8,190 | 19.61 | 0.658 / 1.590 / 2.549 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +54.0% | +29.4% | +12.0 to +45.1% | 0 / 0 | 0 | 24 | +54.0% | +29.4% | positive |
| wide | -65.0% | -38.5% | -74.4 to -11.3% | 0 / 2 | 0 | 22 | -37.0% | -23.0% | failed |

## delivery

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 18,510 | 0 | 48 | 18,558 | 30.54 | 1.190 / 1.815 / 1.825 |
| wide | 24/24 | 0 | 0 | 24 | 24 | 4,964 | 0 | 48 | 5,012 | 14.94 | 0.585 / 0.924 / 0.952 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 8,224 | 0 | 48 | 8,272 | 19.59 | 0.743 / 1.394 / 1.946 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +55.4% | +35.8% | +20.8 to +49.0% | 0 / 0 | 0 | 24 | +55.4% | +35.8% | positive |
| wide | -65.0% | -31.1% | -59.0 to -6.2% | 0 / 0 | 0 | 24 | -65.0% | -31.1% | failed |

## metrics

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 21,246 | 0 | 48 | 21,294 | 35.81 | 1.455 / 2.181 / 2.368 |
| wide | 24/24 | 0 | 0 | 24 | 24 | 12,890 | 0 | 48 | 12,938 | 25.07 | 1.002 / 1.463 / 1.791 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 14,898 | 0 | 48 | 14,946 | 27.56 | 1.102 / 1.638 / 2.048 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +29.8% | +23.0% | +6.7 to +35.7% | 0 / 0 | 0 | 24 | +29.8% | +23.0% | positive |
| wide | -15.5% | -9.9% | -26.1 to +3.5% | 0 / 0 | 0 | 24 | -15.5% | -9.9% | failed |

## staff

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 14,050 | 0 | 48 | 14,098 | 24.88 | 0.953 / 1.508 / 1.702 |
| wide | 24/24 | 0 | 0 | 24 | 24 | 5,770 | 0 | 48 | 5,818 | 14.82 | 0.579 / 0.808 / 0.998 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 7,764 | 0 | 48 | 7,812 | 17.95 | 0.639 / 1.416 / 1.586 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +44.6% | +27.8% | +13.9 to +39.8% | 0 / 0 | 0 | 24 | +44.6% | +27.8% | positive |
| wide | -34.3% | -21.1% | -46.3 to -1.2% | 0 / 0 | 0 | 24 | -34.3% | -21.1% | failed |

## Regressions against unfiltered results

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
