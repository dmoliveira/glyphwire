# Constrained generation with prefix reuse off

Profile `host`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 192 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

Both arms call a real Codex app-server MCP client with the same arguments. **brief** reaches a local table server directly. **wire** wraps the same fixture with the row adapter. Time includes the warm client, subprocess round trip, encoding, local Qwen decision and validation. The benchmark drives the tool call. No hosted model or Codex agent planner was involved.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 96/96 | 0 | 0 | 96 | 96 | 70,174 | 0 | 192 | 70,366 | 146.27 | 1.328 / 3.364 / 3.922 |
| wire | 94/96 | 0 | 2 | 96 | 96 | 27,442 | 0 | 192 | 27,634 | 83.87 | 0.779 / 1.525 / 3.198 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +60.7% | +42.7% | +36.8 to +48.2% | 2 / 0 | 0 | 94 | +61.4% | +43.6% | failed |

## builds

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 17,172 | 0 | 48 | 17,220 | 34.90 | 1.328 / 2.999 / 3.922 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 4,660 | 0 | 48 | 4,708 | 18.71 | 0.718 / 1.525 / 1.763 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +72.7% | +46.4% | +36.7 to +55.4% | 0 / 0 | 0 | 24 | +72.7% | +46.4% | positive |

## delivery

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 18,290 | 0 | 48 | 18,338 | 38.85 | 1.398 / 3.364 / 3.794 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 4,708 | 0 | 48 | 4,756 | 19.10 | 0.710 / 1.500 / 1.583 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +74.1% | +50.8% | +39.4 to +60.3% | 0 / 0 | 0 | 24 | +74.1% | +50.8% | positive |

## metrics

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 20,926 | 0 | 48 | 20,974 | 43.07 | 1.526 / 3.268 / 3.387 |
| wire | 22/24 | 0 | 2 | 24 | 24 | 12,570 | 0 | 48 | 12,618 | 28.10 | 1.143 / 1.741 / 3.198 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +39.8% | +34.8% | +22.5 to +45.9% | 2 / 0 | 0 | 22 | +39.6% | +37.3% | failed |

## staff

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 13,786 | 0 | 48 | 13,834 | 29.45 | 0.905 / 2.735 / 3.804 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 5,504 | 0 | 48 | 5,552 | 17.95 | 0.613 / 1.261 / 1.334 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +59.9% | +39.0% | +25.0 to +48.4% | 0 / 0 | 0 | 24 | +59.9% | +39.0% | positive |

## Regressions against unfiltered results

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`metrics-03/c0:baseline-first`, `metrics-03/c0:candidate-first`

**Gained successes**

None

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

`metrics-03/c0:baseline-first`, `metrics-03/c0:candidate-first`

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
