# Constrained generation with prefix reuse off

Profile `rowgrids`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 480 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

Fresh data. **wire** keeps IDs with their values and can move constant fields to the heading. **brief** is minified JSON. **keyed** repeats the ID-vector method. CSV and TOON are independent controls. The clock starts after all representations have been prepared.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 96/96 | 0 | 0 | 96 | 0 | 69,614 | 0 | 192 | 69,806 | 107.01 | 1.066 / 1.953 / 2.600 |
| csv | 92/96 | 0 | 4 | 96 | 0 | 42,132 | 0 | 192 | 42,324 | 75.93 | 0.743 / 1.165 / 3.004 |
| toon | 92/96 | 0 | 2 | 96 | 0 | 44,340 | 0 | 192 | 44,532 | 81.54 | 0.729 / 1.819 / 2.447 |
| keyed | 48/96 | 0 | 16 | 96 | 0 | 29,602 | 0 | 192 | 29,794 | 68.77 | 0.648 / 1.223 / 2.047 |
| wire | 96/96 | 0 | 0 | 96 | 0 | 26,786 | 0 | 192 | 26,978 | 71.28 | 0.674 / 1.453 / 2.176 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +61.4% | +33.4% | +27.6 to +38.7% | 0 / 0 | 0 | 96 | +61.4% | +33.4% | positive |
| csv | +36.3% | +6.1% | -2.1 to +13.6% | 0 / 4 | 0 | 92 | +35.6% | +5.7% | inconclusive |
| toon | +39.4% | +12.6% | +3.3 to +21.1% | 0 / 4 | 0 | 92 | +38.8% | +12.7% | positive |
| keyed | +9.5% | -3.7% | -12.7 to +4.9% | 0 / 48 | 0 | 48 | +6.8% | -3.2% | failed |

## builds

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 17,126 | 0 | 48 | 17,174 | 24.46 | 0.977 / 1.540 / 1.548 |
| csv | 24/24 | 0 | 0 | 24 | 0 | 10,934 | 0 | 48 | 10,982 | 18.41 | 0.743 / 1.120 / 1.255 |
| toon | 24/24 | 0 | 0 | 24 | 0 | 11,486 | 0 | 48 | 11,534 | 21.66 | 0.729 / 1.832 / 2.447 |
| keyed | 24/24 | 0 | 0 | 24 | 0 | 4,658 | 0 | 48 | 4,706 | 16.48 | 0.573 / 1.055 / 2.047 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 4,498 | 0 | 48 | 4,546 | 14.81 | 0.595 / 0.914 / 1.070 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +73.5% | +39.4% | +29.8 to +48.3% | 0 / 0 | 0 | 24 | +73.5% | +39.4% | positive |
| csv | +58.6% | +19.6% | +5.9 to +31.2% | 0 / 0 | 0 | 24 | +58.6% | +19.6% | positive |
| toon | +60.6% | +31.6% | +13.3 to +43.6% | 0 / 0 | 0 | 24 | +60.6% | +31.6% | positive |
| keyed | +3.4% | +10.1% | -9.6 to +28.2% | 0 / 0 | 0 | 24 | +3.4% | +10.1% | inconclusive |

## delivery

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 18,102 | 0 | 48 | 18,150 | 28.08 | 1.089 / 1.953 / 2.600 |
| csv | 22/24 | 0 | 2 | 24 | 0 | 11,374 | 0 | 48 | 11,422 | 18.90 | 0.714 / 1.286 / 1.307 |
| toon | 22/24 | 0 | 2 | 24 | 0 | 11,926 | 0 | 48 | 11,974 | 20.60 | 0.733 / 1.329 / 1.368 |
| keyed | 10/24 | 0 | 6 | 24 | 0 | 5,294 | 0 | 48 | 5,342 | 14.41 | 0.603 / 0.765 / 0.810 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 4,550 | 0 | 48 | 4,598 | 16.45 | 0.669 / 0.841 / 0.993 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +74.7% | +41.4% | +28.5 to +50.4% | 0 / 0 | 0 | 24 | +74.7% | +41.4% | positive |
| csv | +59.7% | +12.9% | -4.3 to +26.6% | 0 / 2 | 0 | 22 | +59.2% | +11.2% | inconclusive |
| toon | +61.6% | +20.2% | +5.6 to +31.5% | 0 / 2 | 0 | 22 | +61.1% | +19.0% | positive |
| keyed | +13.9% | -14.2% | -27.6 to -2.0% | 0 / 14 | 0 | 10 | +14.0% | -13.6% | failed |

## metrics

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 20,758 | 0 | 48 | 20,806 | 33.27 | 1.235 / 1.964 / 2.462 |
| csv | 24/24 | 0 | 0 | 24 | 0 | 12,934 | 0 | 48 | 12,982 | 23.28 | 0.901 / 1.165 / 3.004 |
| toon | 24/24 | 0 | 0 | 24 | 0 | 13,486 | 0 | 48 | 13,534 | 24.80 | 0.950 / 1.996 / 2.227 |
| keyed | 10/24 | 0 | 4 | 24 | 0 | 12,982 | 0 | 48 | 13,030 | 22.39 | 0.814 / 1.532 / 1.991 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 12,398 | 0 | 48 | 12,446 | 24.27 | 0.968 / 1.643 / 2.176 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +40.2% | +27.1% | +18.9 to +35.6% | 0 / 0 | 0 | 24 | +40.2% | +27.1% | positive |
| csv | +4.1% | -4.2% | -20.1 to +9.9% | 0 / 0 | 0 | 24 | +4.1% | -4.2% | failed |
| toon | +8.0% | +2.1% | -16.7 to +17.3% | 0 / 0 | 0 | 24 | +8.0% | +2.1% | inconclusive |
| keyed | +4.5% | -8.4% | -24.9 to +6.7% | 0 / 14 | 0 | 10 | +4.6% | -14.0% | failed |

## staff

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 13,628 | 0 | 48 | 13,676 | 21.20 | 0.732 / 1.435 / 2.000 |
| csv | 22/24 | 0 | 2 | 24 | 0 | 6,890 | 0 | 48 | 6,938 | 15.34 | 0.585 / 0.986 / 1.120 |
| toon | 22/24 | 0 | 0 | 24 | 0 | 7,442 | 0 | 48 | 7,490 | 14.47 | 0.565 / 0.943 / 0.946 |
| keyed | 4/24 | 0 | 6 | 24 | 0 | 6,668 | 0 | 48 | 6,716 | 15.50 | 0.594 / 1.118 / 1.128 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 5,340 | 0 | 48 | 5,388 | 15.75 | 0.679 / 0.826 / 0.858 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +60.6% | +25.7% | +9.7 to +37.6% | 0 / 0 | 0 | 24 | +60.6% | +25.7% | positive |
| csv | +22.3% | -2.7% | -16.7 to +9.2% | 0 / 2 | 0 | 22 | +22.1% | -2.7% | failed |
| toon | +28.1% | -8.8% | -23.5 to +2.8% | 0 / 2 | 0 | 22 | +28.2% | -7.4% | failed |
| keyed | +19.8% | -1.6% | -19.9 to +12.4% | 0 / 20 | 0 | 4 | +19.2% | -25.0% | failed |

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
