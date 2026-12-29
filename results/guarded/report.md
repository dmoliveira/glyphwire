# Constrained generation with prefix reuse off

Profile `guarded`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 288 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

A new Codex MCP client run compares direct **brief**, unrestricted rows **wide** and **wire**. The candidate requires a constant column and at most one numeric column outside the ID. It keeps other tables unchanged. Time includes the MCP round trip and local Qwen decision. The benchmark initiates each read without a hosted planner.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 96/96 | 0 | 0 | 96 | 96 | 70,178 | 0 | 192 | 70,370 | 130.41 | 1.189 / 2.674 / 3.426 |
| wide | 94/96 | 0 | 2 | 96 | 96 | 27,406 | 0 | 192 | 27,598 | 78.13 | 0.736 / 1.434 / 2.145 |
| wire | 94/96 | 0 | 2 | 96 | 96 | 35,760 | 0 | 192 | 35,952 | 97.29 | 0.874 / 2.026 / 3.615 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +48.9% | +25.4% | +17.0 to +33.5% | 2 / 0 | 0 | 94 | +48.6% | +25.4% | failed |
| wide | -30.3% | -24.5% | -38.7 to -12.1% | 0 / 0 | 0 | 94 | -30.7% | -24.6% | failed |

## builds

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 17,242 | 0 | 48 | 17,290 | 33.41 | 1.337 / 2.480 / 2.875 |
| wide | 24/24 | 0 | 0 | 24 | 24 | 4,664 | 0 | 48 | 4,712 | 19.14 | 0.710 / 1.434 / 1.504 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 4,664 | 0 | 48 | 4,712 | 18.87 | 0.656 / 1.486 / 2.191 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +72.7% | +43.5% | +29.3 to +55.1% | 0 / 0 | 0 | 24 | +72.7% | +43.5% | positive |
| wide | +0.0% | +1.4% | -21.5 to +20.5% | 0 / 0 | 0 | 24 | +0.0% | +1.4% | failed |

## delivery

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 18,286 | 0 | 48 | 18,334 | 30.32 | 1.092 / 2.082 / 3.020 |
| wide | 22/24 | 0 | 2 | 24 | 24 | 4,714 | 0 | 48 | 4,762 | 16.42 | 0.703 / 0.963 / 0.979 |
| wire | 22/24 | 0 | 2 | 24 | 24 | 4,714 | 0 | 48 | 4,762 | 20.07 | 0.748 / 1.553 / 1.982 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +74.0% | +33.8% | +17.8 to +46.7% | 2 / 0 | 0 | 22 | +74.4% | +34.3% | failed |
| wide | +0.0% | -22.2% | -48.2 to -0.6% | 0 / 0 | 0 | 22 | +0.0% | -22.1% | failed |

## metrics

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 20,874 | 0 | 48 | 20,922 | 40.14 | 1.452 / 2.815 / 3.426 |
| wide | 24/24 | 0 | 0 | 24 | 24 | 12,520 | 0 | 48 | 12,568 | 24.27 | 0.951 / 1.623 / 2.145 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 20,874 | 0 | 48 | 20,922 | 37.87 | 1.371 / 3.214 / 3.615 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +0.0% | +5.6% | -7.0 to +17.0% | 0 / 0 | 0 | 24 | +0.0% | +5.6% | failed |
| wide | -66.5% | -56.0% | -86.5 to -33.0% | 0 / 0 | 0 | 24 | -66.5% | -56.0% | failed |

## staff

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 13,776 | 0 | 48 | 13,824 | 26.54 | 0.899 / 1.964 / 2.526 |
| wide | 24/24 | 0 | 0 | 24 | 24 | 5,508 | 0 | 48 | 5,556 | 18.29 | 0.660 / 1.193 / 1.593 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 5,508 | 0 | 48 | 5,556 | 20.48 | 0.750 / 1.422 / 1.739 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +59.8% | +22.8% | +0.8 to +38.2% | 0 / 0 | 0 | 24 | +59.8% | +22.8% | positive |
| wide | +0.0% | -12.0% | -32.9 to +2.3% | 0 / 0 | 0 | 24 | +0.0% | -12.0% | failed |

## Regressions against unfiltered results

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`delivery-07/c0:candidate-first`, `delivery-07/c0:baseline-first`

**Gained successes**

None

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

`delivery-07/c0:candidate-first`, `delivery-07/c0:baseline-first`

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
