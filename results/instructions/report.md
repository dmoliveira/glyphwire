# Free generation with prefix reuse off

Profile `selection`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 384 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The **wire** arm uses fixed codes beside each option with no output mask. **skill** places the entire skill file before the same menu, **bare** uses just an ID, and **brief** uses terse verbs. These are new menus for the previously tested requests. One formatting retry is allowed.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 42/96 | 56 | 0 | 152 | 30 | 17,534 | 0 | 922 | 18,456 | 113.78 | 0.942 / 2.625 / 3.245 |
| bare | 30/96 | 64 | 2 | 160 | 16 | 17,618 | 0 | 1,048 | 18,666 | 124.77 | 1.302 / 2.920 / 3.266 |
| skill | 82/96 | 4 | 2 | 100 | 70 | 19,752 | 0 | 224 | 19,976 | 50.90 | 0.463 / 0.779 / 2.161 |
| wire | 52/96 | 42 | 2 | 138 | 40 | 14,868 | 0 | 736 | 15,604 | 94.67 | 0.565 / 2.639 / 2.890 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +15.5% | +16.8% | -4.7 to +34.5% | 12 / 22 | 0 | 30 | +13.0% | +28.8% | failed |
| bare | +16.4% | +24.1% | +6.5 to +39.3% | 4 / 26 | 0 | 26 | -0.2% | +1.8% | failed |
| skill | +21.9% | -86.0% | -136.6 to -40.4% | 38 / 8 | 4 | 44 | +47.9% | +18.9% | failed |

## absent

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 12/16 | 6 | 0 | 22 | 0 | 2,386 | 0 | 88 | 2,474 | 12.83 | 0.451 / 3.245 / 3.245 |
| bare | 14/16 | 0 | 2 | 16 | 0 | 1,552 | 0 | 32 | 1,584 | 5.75 | 0.294 / 0.672 / 0.672 |
| skill | 12/16 | 2 | 2 | 18 | 0 | 3,494 | 0 | 36 | 3,530 | 8.80 | 0.390 / 2.161 / 2.161 |
| wire | 12/16 | 2 | 2 | 18 | 0 | 1,824 | 0 | 52 | 1,876 | 7.91 | 0.294 / 1.724 / 1.724 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +24.2% | +38.3% | -38.6 to +71.8% | 2 / 2 | 0 | 10 | +24.9% | +34.6% | failed |
| bare | -18.4% | -37.7% | -106.4 to +12.0% | 2 / 0 | 0 | 12 | -0.2% | -4.5% | failed |
| skill | +46.9% | +10.1% | -87.3 to +58.1% | 2 / 2 | 0 | 10 | +48.7% | +19.6% | failed |

## help

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 0/40 | 40 | 0 | 80 | 0 | 9,006 | 0 | 604 | 9,610 | 70.20 | 1.726 / 2.639 / 2.871 |
| bare | 2/40 | 38 | 0 | 78 | 2 | 8,210 | 0 | 500 | 8,710 | 58.47 | 1.371 / 2.550 / 2.780 |
| skill | 38/40 | 0 | 0 | 40 | 38 | 7,542 | 0 | 80 | 7,622 | 19.33 | 0.473 / 0.705 / 0.779 |
| wire | 16/40 | 24 | 0 | 64 | 16 | 6,542 | 0 | 336 | 6,878 | 43.43 | 0.958 / 2.092 / 2.543 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +28.4% | +38.1% | +22.2 to +54.4% | 0 / 16 | 0 | 0 | — | — | failed |
| bare | +21.0% | +25.7% | +3.0 to +45.7% | 0 / 14 | 0 | 2 | +0.0% | -43.7% | failed |
| skill | +9.8% | -124.7% | -181.2 to -69.0% | 22 / 0 | 2 | 16 | +49.8% | +14.1% | failed |

## source

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 30/40 | 10 | 0 | 50 | 30 | 6,142 | 0 | 230 | 6,372 | 30.75 | 0.554 / 2.138 / 2.563 |
| bare | 14/40 | 26 | 0 | 66 | 14 | 7,856 | 0 | 516 | 8,372 | 60.55 | 1.496 / 2.988 / 3.266 |
| skill | 32/40 | 2 | 0 | 42 | 32 | 8,716 | 0 | 108 | 8,824 | 22.77 | 0.463 / 1.199 / 1.820 |
| wire | 24/40 | 16 | 0 | 56 | 24 | 6,502 | 0 | 348 | 6,850 | 43.33 | 0.468 / 2.793 / 2.890 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | -7.5% | -40.9% | -102.4 to +1.0% | 10 / 4 | 0 | 20 | +6.5% | +25.9% | failed |
| bare | +18.2% | +28.4% | +1.5 to +51.9% | 2 / 12 | 0 | 12 | -0.3% | +9.9% | failed |
| skill | +22.4% | -90.3% | -185.7 to -17.2% | 14 / 6 | 2 | 18 | +46.0% | +22.7% | failed |

## Regressions against terse verbs

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`absent-07/c0:baseline-first`, `absent-07/c0:candidate-first`, `source-00/c0:candidate-first`, `source-00/c0:baseline-first`, `source-12/c0:baseline-first`, `source-12/c0:candidate-first`, `source-13/c0:candidate-first`, `source-13/c0:baseline-first`, `source-17/c0:candidate-first`, `source-17/c0:baseline-first`, `source-18/c0:baseline-first`, `source-18/c0:candidate-first`

**Gained successes**

`absent-04/c0:candidate-first`, `absent-04/c0:baseline-first`, `help-03/c0:candidate-first`, `help-03/c0:baseline-first`, `help-04/c0:candidate-first`, `help-04/c0:baseline-first`, `help-07/c0:baseline-first`, `help-07/c0:candidate-first`, `help-08/c0:candidate-first`, `help-08/c0:baseline-first`, `help-12/c0:baseline-first`, `help-12/c0:candidate-first`, `help-17/c0:baseline-first`, `help-17/c0:candidate-first`, `help-18/c0:candidate-first`, `help-18/c0:baseline-first`, `help-19/c0:candidate-first`, `help-19/c0:baseline-first`, `source-03/c0:candidate-first`, `source-03/c0:baseline-first`, `source-16/c0:candidate-first`, `source-16/c0:baseline-first`

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

`absent-05/c0:baseline-first`, `absent-05/c0:candidate-first`

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
