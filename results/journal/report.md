# Constrained generation with prefix reuse off

Profile `journal`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 576 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The candidate **wire** tests a reversible log template or exact runs. **brief** is the original log. **runs** tests only exact repeats. **engine** and **trim** are separate Caveman components. **rtk** is RTK OSS log. No retrieval is allowed. All representations were prepared before timing. The clock measures the local model decision and validation only.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 94/96 | 0 | 0 | 96 | 0 | 96,296 | 0 | 192 | 96,488 | 159.29 | 1.331 / 4.098 / 6.204 |
| runs | 94/96 | 0 | 0 | 96 | 0 | 63,014 | 0 | 192 | 63,206 | 116.88 | 1.073 / 2.381 / 4.969 |
| rtk | 58/96 | 0 | 4 | 96 | 0 | 18,956 | 0 | 192 | 19,148 | 70.92 | 0.662 / 1.280 / 3.428 |
| engine | 94/96 | 0 | 0 | 96 | 0 | 77,610 | 0 | 192 | 77,802 | 141.46 | 1.341 / 2.658 / 5.095 |
| trim | 94/96 | 0 | 0 | 96 | 0 | 49,072 | 0 | 192 | 49,264 | 99.03 | 0.873 / 2.209 / 3.375 |
| wire | 86/96 | 0 | 0 | 96 | 0 | 35,694 | 0 | 192 | 35,886 | 79.34 | 0.701 / 1.534 / 3.875 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +62.8% | +50.2% | +42.0 to +57.0% | 8 / 0 | 0 | 86 | +63.3% | +51.8% | failed |
| runs | +43.2% | +32.1% | +19.2 to +42.6% | 8 / 0 | 0 | 86 | +41.3% | +29.3% | failed |
| rtk | -87.4% | -11.9% | -28.5 to +1.1% | 0 / 28 | 0 | 58 | -62.0% | -5.1% | failed |
| engine | +53.9% | +43.9% | +35.0 to +51.2% | 8 / 0 | 0 | 86 | +53.5% | +43.7% | failed |
| trim | +27.2% | +19.9% | +4.3 to +32.0% | 8 / 0 | 0 | 86 | +21.7% | +13.9% | failed |

## incident

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 16,878 | 0 | 48 | 16,926 | 27.10 | 1.083 / 1.652 / 2.308 |
| runs | 24/24 | 0 | 0 | 24 | 0 | 16,878 | 0 | 48 | 16,926 | 27.84 | 1.141 / 1.634 / 1.652 |
| rtk | 24/24 | 0 | 0 | 24 | 0 | 8,512 | 0 | 48 | 8,560 | 21.76 | 0.708 / 1.627 / 3.428 |
| engine | 24/24 | 0 | 0 | 24 | 0 | 16,878 | 0 | 48 | 16,926 | 33.57 | 1.255 / 2.373 / 3.176 |
| trim | 24/24 | 0 | 0 | 24 | 0 | 10,054 | 0 | 48 | 10,102 | 19.78 | 0.681 / 1.596 / 1.636 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 8,550 | 0 | 48 | 8,598 | 17.39 | 0.623 / 1.052 / 2.664 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +49.2% | +35.8% | +13.9 to +51.6% | 0 / 0 | 0 | 24 | +49.2% | +35.8% | positive |
| runs | +49.2% | +37.5% | +23.1 to +48.9% | 0 / 0 | 0 | 24 | +49.2% | +37.5% | positive |
| rtk | -0.4% | +20.1% | +4.1 to +31.0% | 0 / 0 | 0 | 24 | -0.4% | +20.1% | failed |
| engine | +49.2% | +48.2% | +31.6 to +60.4% | 0 / 0 | 0 | 24 | +49.2% | +48.2% | positive |
| trim | +14.9% | +12.1% | -19.4 to +34.1% | 0 / 0 | 0 | 24 | +14.9% | +12.1% | inconclusive |

## repeats

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 45,646 | 0 | 48 | 45,694 | 72.71 | 2.865 / 4.563 / 6.204 |
| runs | 24/24 | 0 | 0 | 24 | 0 | 12,364 | 0 | 48 | 12,412 | 21.67 | 0.795 / 1.449 / 1.892 |
| rtk | 18/24 | 0 | 4 | 24 | 0 | 3,674 | 0 | 48 | 3,722 | 16.35 | 0.662 / 1.029 / 1.110 |
| engine | 24/24 | 0 | 0 | 24 | 0 | 26,960 | 0 | 48 | 27,008 | 40.31 | 1.631 / 2.658 / 3.439 |
| trim | 24/24 | 0 | 0 | 24 | 0 | 7,878 | 0 | 48 | 7,926 | 19.54 | 0.766 / 1.277 / 1.616 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 12,364 | 0 | 48 | 12,412 | 26.41 | 0.877 / 2.445 / 3.875 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +72.8% | +63.7% | +53.5 to +71.1% | 0 / 0 | 0 | 24 | +72.8% | +63.7% | positive |
| runs | +0.0% | -21.8% | -49.1 to -0.6% | 0 / 0 | 0 | 24 | +0.0% | -21.8% | failed |
| rtk | -233.5% | -61.5% | -109.1 to -28.3% | 0 / 6 | 0 | 18 | -217.1% | -52.6% | failed |
| engine | +54.0% | +34.5% | +14.1 to +48.3% | 0 / 0 | 0 | 24 | +54.0% | +34.5% | positive |
| trim | -56.6% | -35.2% | -78.1 to -4.4% | 0 / 0 | 0 | 24 | -56.6% | -35.2% | failed |

## routine

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 16,888 | 0 | 48 | 16,936 | 31.64 | 1.147 / 2.783 / 4.098 |
| runs | 24/24 | 0 | 0 | 24 | 0 | 16,888 | 0 | 48 | 16,936 | 36.22 | 1.264 / 2.603 / 4.969 |
| rtk | 8/24 | 0 | 0 | 24 | 0 | 3,456 | 0 | 48 | 3,504 | 16.38 | 0.616 / 1.280 / 1.432 |
| engine | 24/24 | 0 | 0 | 24 | 0 | 16,888 | 0 | 48 | 16,936 | 29.80 | 1.107 / 2.103 / 2.990 |
| trim | 24/24 | 0 | 0 | 24 | 0 | 16,002 | 0 | 48 | 16,050 | 27.59 | 0.917 / 2.758 / 2.849 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 7,700 | 0 | 48 | 7,748 | 17.76 | 0.719 / 1.282 / 1.433 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +54.3% | +43.9% | +26.9 to +55.0% | 0 / 0 | 0 | 24 | +54.3% | +43.9% | positive |
| runs | +54.3% | +51.0% | +34.3 to +62.3% | 0 / 0 | 0 | 24 | +54.3% | +51.0% | positive |
| rtk | -121.1% | -8.4% | -26.1 to +4.8% | 0 / 16 | 0 | 8 | -115.9% | -14.2% | failed |
| engine | +54.3% | +40.4% | +26.2 to +51.0% | 0 / 0 | 0 | 24 | +54.3% | +40.4% | positive |
| trim | +51.7% | +35.6% | +19.3 to +48.3% | 0 / 0 | 0 | 24 | +51.7% | +35.6% | positive |

## sequence

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 22/24 | 0 | 0 | 24 | 0 | 16,884 | 0 | 48 | 16,932 | 27.85 | 1.062 / 2.025 / 2.148 |
| runs | 22/24 | 0 | 0 | 24 | 0 | 16,884 | 0 | 48 | 16,932 | 31.14 | 1.097 / 2.253 / 3.806 |
| rtk | 8/24 | 0 | 0 | 24 | 0 | 3,314 | 0 | 48 | 3,362 | 16.42 | 0.666 / 0.971 / 1.006 |
| engine | 22/24 | 0 | 0 | 24 | 0 | 16,884 | 0 | 48 | 16,932 | 37.78 | 1.371 / 2.632 / 5.095 |
| trim | 22/24 | 0 | 0 | 24 | 0 | 15,138 | 0 | 48 | 15,186 | 32.13 | 1.190 / 3.075 / 3.375 |
| wire | 14/24 | 0 | 0 | 24 | 0 | 7,080 | 0 | 48 | 7,128 | 17.79 | 0.655 / 1.302 / 1.534 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +57.9% | +36.1% | +19.8 to +47.8% | 8 / 0 | 0 | 14 | +58.3% | +40.6% | failed |
| runs | +57.9% | +42.9% | +21.7 to +55.7% | 8 / 0 | 0 | 14 | +58.3% | +35.6% | failed |
| rtk | -112.0% | -8.3% | -30.8 to +9.2% | 0 / 6 | 0 | 8 | -86.5% | +7.7% | failed |
| engine | +57.9% | +52.9% | +34.5 to +65.4% | 8 / 0 | 0 | 14 | +58.3% | +57.8% | failed |
| trim | +53.1% | +44.6% | +28.5 to +56.1% | 8 / 0 | 0 | 14 | +48.8% | +39.1% | failed |

## Regressions against unfiltered results

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`sequence-01/c0:candidate-first`, `sequence-01/c0:baseline-first`, `sequence-04/c0:candidate-first`, `sequence-04/c0:baseline-first`, `sequence-05/c0:baseline-first`, `sequence-05/c0:candidate-first`, `sequence-06/c0:candidate-first`, `sequence-06/c0:baseline-first`

**Gained successes**

None

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
