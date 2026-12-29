# Constrained generation with prefix reuse off

Profile `rowlogs`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 576 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

Fresh logs. **wire** uses a literal template with a line per observation or run. **brief** is the original. **template** repeats the earlier JSON template. RTK OSS log, Engine and trim-2 are independent controls. The clock starts after encoding, and recovery calls are excluded for every method.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 88/96 | 0 | 2 | 96 | 0 | 93,494 | 0 | 192 | 93,686 | 165.00 | 1.442 / 4.240 / 5.772 |
| rtk | 56/96 | 0 | 6 | 96 | 0 | 19,176 | 0 | 192 | 19,368 | 71.62 | 0.664 / 1.331 / 1.585 |
| engine | 88/96 | 0 | 2 | 96 | 0 | 77,782 | 0 | 192 | 77,974 | 135.58 | 1.297 / 2.638 / 5.201 |
| trim | 90/96 | 0 | 0 | 96 | 0 | 49,834 | 0 | 192 | 50,026 | 105.89 | 0.976 / 2.283 / 3.489 |
| template | 84/96 | 0 | 0 | 96 | 0 | 35,676 | 0 | 192 | 35,868 | 82.45 | 0.714 / 1.753 / 2.403 |
| wire | 88/96 | 0 | 0 | 96 | 0 | 22,480 | 0 | 192 | 22,672 | 102.12 | 0.791 / 2.840 / 3.584 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +75.8% | +38.1% | +25.3 to +49.5% | 6 / 6 | 0 | 82 | +76.7% | +40.3% | failed |
| rtk | -17.1% | -42.6% | -67.0 to -20.2% | 2 / 34 | 0 | 54 | +1.2% | -45.0% | failed |
| engine | +70.9% | +24.7% | +9.8 to +37.5% | 6 / 6 | 0 | 82 | +71.6% | +27.5% | failed |
| trim | +54.7% | +3.6% | -18.7 to +22.1% | 6 / 4 | 0 | 84 | +53.4% | +3.9% | failed |
| template | +36.8% | -23.9% | -47.8 to -3.2% | 4 / 8 | 0 | 80 | +38.8% | -22.9% | failed |

## incident

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 22/24 | 0 | 2 | 24 | 0 | 16,864 | 0 | 48 | 16,912 | 33.45 | 1.163 / 2.315 / 2.381 |
| rtk | 24/24 | 0 | 0 | 24 | 0 | 8,288 | 0 | 48 | 8,336 | 20.14 | 0.723 / 1.331 / 1.514 |
| engine | 22/24 | 0 | 2 | 24 | 0 | 16,864 | 0 | 48 | 16,912 | 29.05 | 1.118 / 1.812 / 2.711 |
| trim | 24/24 | 0 | 0 | 24 | 0 | 10,954 | 0 | 48 | 11,002 | 23.75 | 0.886 / 1.607 / 3.489 |
| template | 24/24 | 0 | 0 | 24 | 0 | 8,540 | 0 | 48 | 8,588 | 20.79 | 0.741 / 1.457 / 1.753 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 6,288 | 0 | 48 | 6,336 | 24.93 | 0.762 / 2.742 / 3.049 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +62.5% | +25.5% | -9.8 to +49.3% | 0 / 2 | 0 | 22 | +62.7% | +20.9% | inconclusive |
| rtk | +24.0% | -23.8% | -65.4 to +8.4% | 0 / 0 | 0 | 24 | +24.0% | -23.8% | failed |
| engine | +62.5% | +14.2% | -21.0 to +40.3% | 0 / 2 | 0 | 22 | +62.7% | +13.9% | inconclusive |
| trim | +42.4% | -5.0% | -55.3 to +31.5% | 0 / 0 | 0 | 24 | +42.4% | -5.0% | failed |
| template | +26.2% | -19.9% | -63.0 to +11.2% | 0 / 0 | 0 | 24 | +26.2% | -19.9% | failed |

## repeats

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 42,854 | 0 | 48 | 42,902 | 70.32 | 2.694 / 5.147 / 5.772 |
| rtk | 18/24 | 0 | 6 | 24 | 0 | 3,872 | 0 | 48 | 3,920 | 17.12 | 0.597 / 1.176 / 1.578 |
| engine | 24/24 | 0 | 0 | 24 | 0 | 27,142 | 0 | 48 | 27,190 | 44.40 | 1.657 / 2.984 / 5.201 |
| trim | 24/24 | 0 | 0 | 24 | 0 | 7,208 | 0 | 48 | 7,256 | 19.02 | 0.689 / 1.419 / 1.780 |
| template | 24/24 | 0 | 0 | 24 | 0 | 12,358 | 0 | 48 | 12,406 | 25.52 | 0.856 / 1.845 / 2.403 |
| wire | 22/24 | 0 | 0 | 24 | 0 | 4,576 | 0 | 48 | 4,624 | 34.64 | 1.073 / 3.196 / 3.584 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +89.2% | +50.7% | +29.9 to +67.9% | 2 / 0 | 0 | 22 | +89.4% | +52.3% | failed |
| rtk | -18.0% | -102.3% | -164.2 to -43.9% | 2 / 6 | 0 | 16 | -20.2% | -109.3% | failed |
| engine | +83.0% | +22.0% | -10.0 to +48.8% | 2 / 0 | 0 | 22 | +83.3% | +24.9% | failed |
| trim | +36.3% | -82.1% | -150.4 to -21.2% | 2 / 0 | 0 | 22 | +35.9% | -77.9% | failed |
| template | +62.7% | -35.7% | -100.9 to +13.8% | 2 / 0 | 0 | 22 | +63.2% | -31.7% | failed |

## routine

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 16,888 | 0 | 48 | 16,936 | 31.59 | 1.208 / 2.440 / 2.583 |
| rtk | 8/24 | 0 | 0 | 24 | 0 | 3,374 | 0 | 48 | 3,422 | 18.47 | 0.680 / 1.228 / 1.585 |
| engine | 24/24 | 0 | 0 | 24 | 0 | 16,888 | 0 | 48 | 16,936 | 32.65 | 1.450 / 1.990 / 2.941 |
| trim | 24/24 | 0 | 0 | 24 | 0 | 16,888 | 0 | 48 | 16,936 | 34.33 | 1.270 / 2.372 / 2.958 |
| template | 24/24 | 0 | 0 | 24 | 0 | 7,694 | 0 | 48 | 7,742 | 18.26 | 0.699 / 1.044 / 1.394 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 5,846 | 0 | 48 | 5,894 | 21.35 | 0.723 / 1.720 / 2.840 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +65.2% | +32.4% | +12.3 to +47.0% | 0 / 0 | 0 | 24 | +65.2% | +32.4% | positive |
| rtk | -72.2% | -15.6% | -44.3 to +6.6% | 0 / 16 | 0 | 8 | -68.9% | -11.2% | failed |
| engine | +65.2% | +34.6% | +14.8 to +48.5% | 0 / 0 | 0 | 24 | +65.2% | +34.6% | positive |
| trim | +65.2% | +37.8% | +15.4 to +52.1% | 0 / 0 | 0 | 24 | +65.2% | +37.8% | positive |
| template | +23.9% | -17.0% | -40.8 to +2.1% | 0 / 0 | 0 | 24 | +23.9% | -17.0% | failed |

## sequence

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 18/24 | 0 | 0 | 24 | 0 | 16,888 | 0 | 48 | 16,936 | 29.64 | 1.100 / 1.788 / 2.568 |
| rtk | 6/24 | 0 | 0 | 24 | 0 | 3,642 | 0 | 48 | 3,690 | 15.89 | 0.548 / 1.156 / 1.333 |
| engine | 18/24 | 0 | 0 | 24 | 0 | 16,888 | 0 | 48 | 16,936 | 29.49 | 1.128 / 2.110 / 2.186 |
| trim | 18/24 | 0 | 0 | 24 | 0 | 14,784 | 0 | 48 | 14,832 | 28.80 | 1.130 / 2.223 / 2.365 |
| template | 12/24 | 0 | 0 | 24 | 0 | 7,084 | 0 | 48 | 7,132 | 17.88 | 0.676 / 1.367 / 1.755 |
| wire | 18/24 | 0 | 0 | 24 | 0 | 5,770 | 0 | 48 | 5,818 | 21.20 | 0.713 / 2.168 / 2.593 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +65.6% | +28.5% | -1.1 to +46.0% | 4 / 4 | 0 | 14 | +66.6% | +41.9% | failed |
| rtk | -57.7% | -33.4% | -93.5 to -2.0% | 0 / 12 | 0 | 6 | -53.3% | -14.8% | failed |
| engine | +65.6% | +28.1% | -9.0 to +47.8% | 4 / 4 | 0 | 14 | +66.6% | +42.0% | failed |
| trim | +60.8% | +26.4% | +5.8 to +41.3% | 4 / 4 | 0 | 14 | +58.0% | +36.7% | failed |
| template | +18.4% | -18.6% | -73.4 to +12.1% | 2 / 8 | 0 | 10 | +15.6% | -16.5% | failed |

## Regressions against unfiltered results

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`repeats-10/c0:baseline-first`, `repeats-10/c0:candidate-first`, `sequence-02/c0:baseline-first`, `sequence-02/c0:candidate-first`, `sequence-08/c0:candidate-first`, `sequence-08/c0:baseline-first`

**Gained successes**

`incident-11/c0:baseline-first`, `incident-11/c0:candidate-first`, `sequence-01/c0:candidate-first`, `sequence-01/c0:baseline-first`, `sequence-10/c0:baseline-first`, `sequence-10/c0:candidate-first`

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
