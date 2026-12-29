# Constrained generation with prefix reuse off

Profile `transfer`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 384 task attempts from 96 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The candidate **wire** runs the opt-in typed filter. **brief** sends the original minified JSON, JSON Lines or raw log. Both use the same ID grammar and STOP. A tiny unmodified payload is the negative control. Tool data is already available before the measured decision.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 188/192 | 0 | 4 | 192 | 0 | 98,268 | 0 | 384 | 98,652 | 176.43 | 0.809 / 1.836 / 2.864 |
| wire | 180/192 | 0 | 12 | 192 | 0 | 58,074 | 0 | 384 | 58,458 | 154.56 | 0.714 / 1.764 / 2.327 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +40.7% | +12.4% | +3.2 to +20.9% | 8 / 0 | 0 | 180 | +41.2% | +10.7% | failed |

## catalog

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 32/32 | 0 | 0 | 32 | 0 | 18,972 | 0 | 64 | 19,036 | 31.21 | 0.952 / 2.017 / 2.063 |
| wire | 32/32 | 0 | 0 | 32 | 0 | 14,588 | 0 | 64 | 14,652 | 24.53 | 0.722 / 1.399 / 1.601 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +23.0% | +21.4% | +11.8 to +29.8% | 0 / 0 | 0 | 32 | +23.0% | +21.4% | positive |

## events

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 32/32 | 0 | 0 | 32 | 0 | 17,664 | 0 | 64 | 17,728 | 29.72 | 0.755 / 2.043 / 2.864 |
| wire | 32/32 | 0 | 0 | 32 | 0 | 9,504 | 0 | 64 | 9,568 | 22.85 | 0.742 / 1.019 / 1.193 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +46.0% | +23.1% | +5.0 to +37.7% | 0 / 0 | 0 | 32 | +46.0% | +23.1% | positive |

## issues

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 28/32 | 0 | 4 | 32 | 0 | 17,904 | 0 | 64 | 17,968 | 30.75 | 0.891 / 1.496 / 2.012 |
| wire | 24/32 | 0 | 8 | 32 | 0 | 11,440 | 0 | 64 | 11,504 | 24.50 | 0.719 / 1.402 / 1.432 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +36.0% | +20.3% | +4.7 to +33.8% | 4 / 0 | 0 | 24 | +36.0% | +11.9% | failed |

## logs

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 32/32 | 0 | 0 | 32 | 0 | 25,760 | 0 | 64 | 25,824 | 40.55 | 1.066 / 2.685 / 3.803 |
| wire | 32/32 | 0 | 0 | 32 | 0 | 9,214 | 0 | 64 | 9,278 | 40.07 | 1.169 / 2.327 / 2.337 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +64.1% | +1.2% | -30.9 to +28.0% | 0 / 0 | 0 | 32 | +64.1% | +1.2% | inconclusive |

## search

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 32/32 | 0 | 0 | 32 | 0 | 15,248 | 0 | 64 | 15,312 | 28.70 | 0.834 / 1.653 / 1.764 |
| wire | 28/32 | 0 | 4 | 32 | 0 | 10,608 | 0 | 64 | 10,672 | 25.71 | 0.707 / 1.680 / 1.764 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +30.3% | +10.4% | -12.5 to +27.1% | 4 / 0 | 0 | 28 | +29.7% | +9.3% | failed |

## tiny

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 32/32 | 0 | 0 | 32 | 0 | 2,720 | 0 | 64 | 2,784 | 15.50 | 0.489 / 0.793 / 0.929 |
| wire | 32/32 | 0 | 0 | 32 | 0 | 2,720 | 0 | 64 | 2,784 | 16.91 | 0.492 / 1.070 / 1.203 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +0.0% | -9.1% | -32.2 to +10.7% | 0 / 0 | 0 | 32 | +0.0% | -9.1% | failed |

## Regressions against unfiltered results

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`issues-07/c0:baseline-first`, `issues-07/c0:candidate-first`, `issues-11/c0:baseline-first`, `issues-11/c0:candidate-first`, `search-03/c0:candidate-first`, `search-03/c0:baseline-first`, `search-15/c0:candidate-first`, `search-15/c0:baseline-first`

**Gained successes**

None

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

`issues-07/c0:baseline-first`, `issues-07/c0:candidate-first`, `issues-11/c0:baseline-first`, `issues-11/c0:candidate-first`, `search-03/c0:candidate-first`, `search-03/c0:baseline-first`, `search-15/c0:candidate-first`, `search-15/c0:baseline-first`

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
