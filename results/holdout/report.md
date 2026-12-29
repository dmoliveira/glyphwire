# Constrained generation with prefix reuse off

Profile `combined`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 320 task attempts from 40 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The candidate is **wire**. **brief** uses terse verbs, **english** uses fixed sentences, and **json** uses minified action objects. Each arm sees commands beside each choice and uses the same adaptive record optimizer. The wire arm uses local lowercase aliases, STOP and OK, plus typed patches.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 50/80 | 0 | 10 | 114 | 44 | 27,728 | 0 | 780 | 28,508 | 94.06 | 0.898 / 2.650 / 4.526 |
| json | 62/80 | 0 | 8 | 154 | 78 | 47,406 | 0 | 1,812 | 49,218 | 171.83 | 1.593 / 5.863 / 8.767 |
| brief | 56/80 | 0 | 8 | 124 | 52 | 26,934 | 0 | 502 | 27,436 | 78.98 | 0.784 / 2.041 / 4.726 |
| wire | 56/80 | 0 | 8 | 134 | 64 | 29,394 | 0 | 470 | 29,864 | 69.81 | 0.462 / 2.568 / 3.699 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | -4.8% | +25.8% | +6.5 to +41.3% | 6 / 12 | 8 | 44 | +14.6% | +40.3% | failed |
| json | +39.3% | +59.4% | +50.8 to +67.8% | 12 / 6 | 0 | 50 | +29.7% | +50.7% | failed |
| brief | -8.8% | +11.6% | -7.4 to +27.9% | 8 / 8 | 6 | 48 | +4.5% | +20.3% | failed |

## handoff

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 16/20 | 0 | 0 | 36 | 16 | 9,604 | 0 | 336 | 9,940 | 31.50 | 1.599 / 2.327 / 2.886 |
| json | 14/20 | 0 | 0 | 40 | 14 | 12,296 | 0 | 500 | 12,796 | 42.51 | 2.003 / 3.073 / 3.554 |
| brief | 16/20 | 0 | 0 | 40 | 16 | 8,616 | 0 | 180 | 8,796 | 19.51 | 0.900 / 1.344 / 1.615 |
| wire | 10/20 | 0 | 0 | 32 | 10 | 7,140 | 0 | 124 | 7,264 | 18.88 | 0.830 / 1.734 / 2.566 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | +26.9% | +40.1% | +20.4 to +56.2% | 6 / 0 | 0 | 10 | +21.5% | +49.3% | failed |
| json | +43.2% | +55.6% | +43.5 to +66.7% | 8 / 4 | 0 | 6 | +35.3% | +42.7% | failed |
| brief | +17.4% | +3.2% | -35.7 to +31.8% | 8 / 2 | 0 | 8 | +5.6% | +0.9% | failed |

## lookup

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 16/20 | 0 | 4 | 20 | 0 | 7,312 | 0 | 100 | 7,412 | 17.12 | 0.704 / 1.346 / 1.898 |
| json | 16/20 | 0 | 4 | 20 | 0 | 9,240 | 0 | 200 | 9,440 | 23.21 | 0.970 / 2.280 / 2.385 |
| brief | 16/20 | 0 | 4 | 20 | 0 | 7,048 | 0 | 60 | 7,108 | 17.54 | 0.780 / 1.514 / 1.537 |
| wire | 16/20 | 0 | 4 | 20 | 0 | 6,784 | 0 | 40 | 6,824 | 10.99 | 0.418 / 1.258 / 2.017 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | +7.9% | +35.8% | +4.6 to +58.9% | 0 / 0 | 0 | 16 | +7.8% | +41.2% | positive |
| json | +27.7% | +52.6% | +28.5 to +67.4% | 0 / 0 | 0 | 16 | +27.2% | +49.3% | positive |
| brief | +4.0% | +37.4% | +3.9 to +59.4% | 0 / 0 | 0 | 16 | +3.9% | +42.7% | positive |

## repair

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 6/20 | 0 | 0 | 38 | 18 | 7,732 | 0 | 242 | 7,974 | 32.26 | 1.122 / 4.474 / 4.526 |
| json | 18/20 | 0 | 0 | 74 | 54 | 22,010 | 0 | 928 | 22,938 | 88.06 | 4.148 / 6.388 / 8.767 |
| brief | 8/20 | 0 | 0 | 44 | 24 | 8,610 | 0 | 206 | 8,816 | 33.82 | 1.355 / 3.432 / 4.726 |
| wire | 14/20 | 0 | 0 | 62 | 42 | 12,970 | 0 | 266 | 13,236 | 34.33 | 1.955 / 3.571 / 3.699 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | -66.0% | -6.4% | -70.9 to +28.4% | 0 / 8 | 8 | 6 | +13.7% | +27.2% | failed |
| json | +42.3% | +61.0% | +47.1 to +74.8% | 4 / 0 | 0 | 14 | +28.3% | +48.9% | failed |
| brief | -50.1% | -1.5% | -40.9 to +25.6% | 0 / 6 | 6 | 8 | +3.9% | +9.0% | failed |

## route

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 12/20 | 0 | 6 | 20 | 10 | 3,080 | 0 | 102 | 3,182 | 13.18 | 0.571 / 1.231 / 1.241 |
| json | 14/20 | 0 | 4 | 20 | 10 | 3,860 | 0 | 184 | 4,044 | 18.05 | 0.868 / 1.291 / 1.715 |
| brief | 16/20 | 0 | 4 | 20 | 12 | 2,660 | 0 | 56 | 2,716 | 8.11 | 0.298 / 0.784 / 0.807 |
| wire | 16/20 | 0 | 4 | 20 | 12 | 2,500 | 0 | 40 | 2,540 | 5.61 | 0.282 / 0.406 / 0.461 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | +20.2% | +57.4% | +47.3 to +65.4% | 0 / 4 | 0 | 12 | +20.2% | +53.2% | positive |
| json | +37.2% | +68.9% | +65.2 to +72.7% | 0 / 2 | 0 | 14 | +37.1% | +68.8% | positive |
| brief | +6.5% | +30.9% | +4.6 to +48.1% | 0 / 0 | 0 | 16 | +6.5% | +30.2% | inconclusive |

## Regressions against terse verbs

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`handoff-13/c0:candidate-first`, `handoff-13/c0:baseline-first`, `handoff-14/c0:candidate-first`, `handoff-14/c0:baseline-first`, `handoff-15/c0:baseline-first`, `handoff-15/c0:candidate-first`, `handoff-21/c0:candidate-first`, `handoff-21/c0:baseline-first`

**Gained successes**

`handoff-20/c0:candidate-first`, `handoff-20/c0:baseline-first`, `repair-12/c0:candidate-first`, `repair-12/c0:baseline-first`, `repair-20/c0:baseline-first`, `repair-20/c0:candidate-first`, `repair-21/c0:candidate-first`, `repair-21/c0:baseline-first`

**Extra turns at equal or better outcomes**

`repair-12/c0:candidate-first`, `repair-12/c0:baseline-first`, `repair-20/c0:baseline-first`, `repair-20/c0:candidate-first`, `repair-21/c0:candidate-first`, `repair-21/c0:baseline-first`

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
