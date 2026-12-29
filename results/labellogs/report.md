# Constrained generation with prefix reuse off

Profile `labellogs`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 576 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

Fresh logs. **wire** keeps changing field labels next to their values. **brief** is the original. **lines** repeats the prior row template. RTK OSS log, Engine and trim-2 are independent controls. Timing excludes conversion and there is no recovery call.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 90/96 | 0 | 0 | 96 | 0 | 95,786 | 0 | 192 | 95,978 | 174.22 | 1.375 / 4.764 / 5.760 |
| rtk | 58/96 | 0 | 2 | 96 | 0 | 19,420 | 0 | 192 | 19,612 | 79.13 | 0.734 / 1.519 / 4.132 |
| engine | 90/96 | 0 | 0 | 96 | 0 | 77,528 | 0 | 192 | 77,720 | 144.75 | 1.314 / 3.181 / 5.230 |
| trim | 90/96 | 0 | 0 | 96 | 0 | 49,366 | 0 | 192 | 49,558 | 108.90 | 1.034 / 2.236 / 2.899 |
| lines | 92/96 | 0 | 0 | 96 | 0 | 22,468 | 0 | 192 | 22,660 | 90.39 | 0.781 / 1.913 / 4.415 |
| wire | 92/96 | 0 | 0 | 96 | 0 | 31,234 | 0 | 192 | 31,426 | 78.07 | 0.761 / 1.307 / 1.823 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +67.3% | +55.2% | +45.6 to +62.6% | 0 / 2 | 0 | 90 | +68.0% | +56.1% | positive |
| rtk | -60.2% | +1.3% | -9.6 to +12.4% | 0 / 34 | 0 | 58 | -34.0% | +0.8% | failed |
| engine | +59.6% | +46.1% | +38.6 to +52.7% | 0 / 2 | 0 | 90 | +60.0% | +46.9% | positive |
| trim | +36.6% | +28.3% | +21.1 to +34.5% | 0 / 2 | 0 | 90 | +35.1% | +28.9% | positive |
| lines | -38.7% | +13.6% | -1.0 to +26.8% | 4 / 4 | 0 | 88 | -38.2% | +8.6% | failed |

## incident

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 16,888 | 0 | 48 | 16,936 | 34.00 | 1.348 / 2.312 / 2.815 |
| rtk | 24/24 | 0 | 0 | 24 | 0 | 8,386 | 0 | 48 | 8,434 | 21.05 | 0.864 / 1.326 / 1.515 |
| engine | 24/24 | 0 | 0 | 24 | 0 | 16,888 | 0 | 48 | 16,936 | 35.41 | 1.519 / 2.204 / 2.741 |
| trim | 24/24 | 0 | 0 | 24 | 0 | 10,028 | 0 | 48 | 10,076 | 25.16 | 1.001 / 1.723 / 1.766 |
| lines | 24/24 | 0 | 0 | 24 | 0 | 6,286 | 0 | 48 | 6,334 | 23.80 | 0.911 / 1.376 / 1.520 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 8,560 | 0 | 48 | 8,608 | 21.66 | 0.945 / 1.308 / 1.392 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +49.2% | +36.3% | +22.1 to +46.3% | 0 / 0 | 0 | 24 | +49.2% | +36.3% | positive |
| rtk | -2.1% | -2.9% | -17.9 to +9.0% | 0 / 0 | 0 | 24 | -2.1% | -2.9% | failed |
| engine | +49.2% | +38.8% | +25.6 to +47.5% | 0 / 0 | 0 | 24 | +49.2% | +38.8% | positive |
| trim | +14.6% | +13.9% | -0.6 to +27.5% | 0 / 0 | 0 | 24 | +14.6% | +13.9% | inconclusive |
| lines | -35.9% | +9.0% | -2.3 to +18.3% | 0 / 0 | 0 | 24 | -35.9% | +9.0% | failed |

## repeats

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 45,136 | 0 | 48 | 45,184 | 80.38 | 3.010 / 5.069 / 5.760 |
| rtk | 22/24 | 0 | 2 | 24 | 0 | 3,704 | 0 | 48 | 3,752 | 21.17 | 0.546 / 1.730 / 4.132 |
| engine | 24/24 | 0 | 0 | 24 | 0 | 26,878 | 0 | 48 | 26,926 | 49.64 | 1.679 / 3.814 / 5.230 |
| trim | 24/24 | 0 | 0 | 24 | 0 | 7,752 | 0 | 48 | 7,800 | 21.97 | 0.743 / 1.835 / 2.154 |
| lines | 20/24 | 0 | 0 | 24 | 0 | 4,570 | 0 | 48 | 4,618 | 26.63 | 0.879 / 2.907 / 3.092 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 6,522 | 0 | 48 | 6,570 | 16.85 | 0.661 / 1.068 / 1.262 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +85.5% | +79.0% | +75.3 to +81.8% | 0 / 0 | 0 | 24 | +85.5% | +79.0% | positive |
| rtk | -75.1% | +20.4% | -3.2 to +38.5% | 0 / 2 | 0 | 22 | -71.8% | +9.0% | failed |
| engine | +75.6% | +66.0% | +57.8 to +71.8% | 0 / 0 | 0 | 24 | +75.6% | +66.0% | positive |
| trim | +15.8% | +23.3% | +7.0 to +35.6% | 0 / 0 | 0 | 24 | +15.8% | +23.3% | positive |
| lines | -42.3% | +36.7% | +10.8 to +52.6% | 0 / 4 | 0 | 20 | -42.0% | +22.6% | failed |

## routine

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 16,876 | 0 | 48 | 16,924 | 28.55 | 1.183 / 2.005 / 2.012 |
| rtk | 6/24 | 0 | 0 | 24 | 0 | 3,694 | 0 | 48 | 3,742 | 18.33 | 0.751 / 1.280 / 1.285 |
| engine | 24/24 | 0 | 0 | 24 | 0 | 16,876 | 0 | 48 | 16,924 | 31.41 | 1.114 / 2.386 / 2.904 |
| trim | 24/24 | 0 | 0 | 24 | 0 | 16,876 | 0 | 48 | 16,924 | 31.13 | 1.158 / 2.236 / 2.385 |
| lines | 24/24 | 0 | 0 | 24 | 0 | 5,842 | 0 | 48 | 5,890 | 23.10 | 0.685 / 2.716 / 4.415 |
| wire | 24/24 | 0 | 0 | 24 | 0 | 8,212 | 0 | 48 | 8,260 | 19.50 | 0.740 / 1.134 / 1.601 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +51.2% | +31.7% | +23.9 to +38.5% | 0 / 0 | 0 | 24 | +51.2% | +31.7% | positive |
| rtk | -120.7% | -6.4% | -21.3 to +7.6% | 0 / 18 | 0 | 6 | -129.0% | -12.8% | failed |
| engine | +51.2% | +37.9% | +31.5 to +42.9% | 0 / 0 | 0 | 24 | +51.2% | +37.9% | positive |
| trim | +51.2% | +37.4% | +29.4 to +45.5% | 0 / 0 | 0 | 24 | +51.2% | +37.4% | positive |
| lines | -40.2% | +15.6% | -18.6 to +43.0% | 0 / 0 | 0 | 24 | -40.2% | +15.6% | failed |

## sequence

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 18/24 | 0 | 0 | 24 | 0 | 16,886 | 0 | 48 | 16,934 | 31.29 | 1.200 / 2.237 / 2.257 |
| rtk | 6/24 | 0 | 0 | 24 | 0 | 3,636 | 0 | 48 | 3,684 | 18.58 | 0.734 / 1.330 / 2.189 |
| engine | 18/24 | 0 | 0 | 24 | 0 | 16,886 | 0 | 48 | 16,934 | 28.28 | 1.083 / 2.084 / 2.290 |
| trim | 18/24 | 0 | 0 | 24 | 0 | 14,710 | 0 | 48 | 14,758 | 30.64 | 1.087 / 2.368 / 2.899 |
| lines | 24/24 | 0 | 0 | 24 | 0 | 5,770 | 0 | 48 | 5,818 | 16.86 | 0.592 / 1.207 / 1.340 |
| wire | 20/24 | 0 | 0 | 24 | 0 | 7,940 | 0 | 48 | 7,988 | 20.05 | 0.710 / 1.259 / 1.823 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +52.8% | +35.9% | +20.4 to +48.5% | 0 / 2 | 0 | 18 | +53.3% | +37.2% | positive |
| rtk | -116.8% | -7.9% | -35.6 to +16.8% | 0 / 14 | 0 | 6 | -96.8% | +0.5% | failed |
| engine | +52.8% | +29.1% | +7.9 to +45.2% | 0 / 2 | 0 | 18 | +53.3% | +29.7% | positive |
| trim | +45.9% | +34.6% | +17.9 to +45.5% | 0 / 2 | 0 | 18 | +43.5% | +38.2% | positive |
| lines | -37.3% | -19.0% | -41.9 to -1.7% | 4 / 0 | 0 | 20 | -35.8% | -19.9% | failed |

## Regressions against unfiltered results

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

None

**Gained successes**

`sequence-10/c0:candidate-first`, `sequence-10/c0:baseline-first`

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
