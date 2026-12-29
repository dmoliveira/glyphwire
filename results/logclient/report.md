# Constrained generation with prefix reuse off

Profile `logclient`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 192 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

Real Codex MCP reads, local Qwen decisions. **brief** gets the original log, **wire** shares constant terms and retains changing labels. The clock includes transport, conversion and local inference. The driver determines the tool call.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 96/96 | 0 | 0 | 96 | 96 | 97,152 | 0 | 192 | 97,344 | 161.27 | 1.328 / 4.162 / 5.056 |
| wire | 96/96 | 0 | 0 | 96 | 96 | 31,902 | 0 | 192 | 32,094 | 71.00 | 0.708 / 1.120 / 1.366 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +67.0% | +56.0% | +47.7 to +62.2% | 0 / 0 | 0 | 96 | +67.0% | +56.0% | positive |

## incident

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 17,040 | 0 | 48 | 17,088 | 31.00 | 1.237 / 1.929 / 2.473 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 8,712 | 0 | 48 | 8,760 | 18.06 | 0.696 / 0.953 / 1.207 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +48.7% | +41.7% | +33.0 to +47.8% | 0 / 0 | 0 | 24 | +48.7% | +41.7% | positive |

## repeats

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 46,008 | 0 | 48 | 46,056 | 75.30 | 3.133 / 4.719 / 5.056 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 6,696 | 0 | 48 | 6,744 | 17.98 | 0.708 / 1.144 / 1.288 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +85.4% | +76.1% | +72.2 to +79.3% | 0 / 0 | 0 | 24 | +85.4% | +76.1% | positive |

## routine

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 17,050 | 0 | 48 | 17,098 | 26.86 | 1.093 / 1.551 / 1.953 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 8,386 | 0 | 48 | 8,434 | 16.82 | 0.689 / 1.015 / 1.094 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +50.7% | +37.4% | +27.9 to +44.6% | 0 / 0 | 0 | 24 | +50.7% | +37.4% | positive |

## sequence

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 17,054 | 0 | 48 | 17,102 | 28.11 | 1.146 / 1.779 / 1.939 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 8,108 | 0 | 48 | 8,156 | 18.14 | 0.702 / 1.120 / 1.366 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +52.3% | +35.5% | +26.4 to +43.1% | 0 / 0 | 0 | 24 | +52.3% | +35.5% | positive |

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
