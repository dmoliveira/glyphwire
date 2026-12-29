# Constrained generation with prefix reuse off

Profile `selective`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 864 task attempts from 144 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The candidate **wire** allows only the event stream and worker log through the filter. **brief** sends all original results. **alltools** applies the earlier filter to every tool. The primary comparison is against **brief** on all six families. All three arms use the same ID grammar and STOP.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 284/288 | 0 | 4 | 288 | 0 | 148,300 | 0 | 576 | 148,876 | 261.63 | 0.760 / 1.816 / 4.720 |
| alltools | 272/288 | 0 | 16 | 288 | 0 | 87,134 | 0 | 576 | 87,710 | 213.66 | 0.602 / 1.800 / 3.458 |
| wire | 284/288 | 0 | 4 | 288 | 0 | 110,366 | 0 | 576 | 110,942 | 251.25 | 0.714 / 2.019 / 3.443 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +25.5% | +4.0% | -3.7 to +11.0% | 0 / 0 | 0 | 284 | +25.8% | +4.3% | inconclusive |
| alltools | -26.5% | -17.6% | -27.1 to -8.8% | 0 / 12 | 0 | 272 | -24.7% | -15.7% | failed |

## catalog

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 48/48 | 0 | 0 | 48 | 0 | 28,422 | 0 | 96 | 28,518 | 47.52 | 0.877 / 1.750 / 3.001 |
| alltools | 48/48 | 0 | 0 | 48 | 0 | 21,846 | 0 | 96 | 21,942 | 35.15 | 0.700 / 1.117 / 1.804 |
| wire | 48/48 | 0 | 0 | 48 | 0 | 28,422 | 0 | 96 | 28,518 | 53.52 | 0.838 / 2.171 / 5.134 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +0.0% | -12.6% | -26.4 to +0.5% | 0 / 0 | 0 | 48 | +0.0% | -12.6% | failed |
| alltools | -30.0% | -52.3% | -76.8 to -29.0% | 0 / 0 | 0 | 48 | -30.0% | -52.3% | failed |

## events

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 48/48 | 0 | 0 | 48 | 0 | 26,484 | 0 | 96 | 26,580 | 44.83 | 0.865 / 1.605 / 2.014 |
| alltools | 48/48 | 0 | 0 | 48 | 0 | 14,244 | 0 | 96 | 14,340 | 30.94 | 0.580 / 1.242 / 1.371 |
| wire | 48/48 | 0 | 0 | 48 | 0 | 14,244 | 0 | 96 | 14,340 | 34.09 | 0.632 / 1.237 / 1.994 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +46.0% | +23.9% | +13.7 to +33.5% | 0 / 0 | 0 | 48 | +46.0% | +23.9% | positive |
| alltools | +0.0% | -10.2% | -22.2 to +0.4% | 0 / 0 | 0 | 48 | +0.0% | -10.2% | failed |

## issues

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 44/48 | 0 | 4 | 48 | 0 | 26,844 | 0 | 96 | 26,940 | 43.48 | 0.824 / 1.804 / 2.369 |
| alltools | 36/48 | 0 | 12 | 48 | 0 | 17,148 | 0 | 96 | 17,244 | 33.19 | 0.591 / 1.074 / 3.165 |
| wire | 44/48 | 0 | 4 | 48 | 0 | 26,844 | 0 | 96 | 26,940 | 47.23 | 0.814 / 2.334 / 4.246 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +0.0% | -8.6% | -25.7 to +6.7% | 0 / 0 | 0 | 44 | +0.0% | -7.7% | failed |
| alltools | -56.2% | -42.3% | -66.3 to -23.9% | 0 / 8 | 0 | 36 | -57.0% | -32.9% | failed |

## logs

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 48/48 | 0 | 0 | 48 | 0 | 39,526 | 0 | 96 | 39,622 | 64.67 | 0.939 / 4.720 / 5.794 |
| alltools | 48/48 | 0 | 0 | 48 | 0 | 13,832 | 0 | 96 | 13,928 | 57.87 | 0.782 / 3.458 / 4.397 |
| wire | 48/48 | 0 | 0 | 48 | 0 | 13,832 | 0 | 96 | 13,928 | 56.23 | 0.779 / 2.771 / 3.221 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +64.8% | +13.1% | -9.6 to +30.3% | 0 / 0 | 0 | 48 | +64.8% | +13.1% | inconclusive |
| alltools | +0.0% | +2.8% | -16.4 to +16.7% | 0 / 0 | 0 | 48 | +0.0% | +2.8% | failed |

## search

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 48/48 | 0 | 0 | 48 | 0 | 22,944 | 0 | 96 | 23,040 | 40.72 | 0.711 / 1.462 / 2.071 |
| alltools | 44/48 | 0 | 4 | 48 | 0 | 15,984 | 0 | 96 | 16,080 | 34.60 | 0.619 / 1.735 / 2.079 |
| wire | 48/48 | 0 | 0 | 48 | 0 | 22,944 | 0 | 96 | 23,040 | 40.25 | 0.739 / 1.403 / 2.678 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +0.0% | +1.1% | -9.9 to +12.0% | 0 / 0 | 0 | 48 | +0.0% | +1.1% | failed |
| alltools | -43.3% | -16.3% | -34.0 to -1.7% | 0 / 4 | 0 | 44 | -42.5% | -16.6% | failed |

## tiny

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 48/48 | 0 | 0 | 48 | 0 | 4,080 | 0 | 96 | 4,176 | 20.41 | 0.372 / 0.908 / 1.082 |
| alltools | 48/48 | 0 | 0 | 48 | 0 | 4,080 | 0 | 96 | 4,176 | 21.91 | 0.360 / 1.125 / 1.664 |
| wire | 48/48 | 0 | 0 | 48 | 0 | 4,080 | 0 | 96 | 4,176 | 19.92 | 0.377 / 0.764 / 1.288 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +0.0% | +2.4% | -15.6 to +17.1% | 0 / 0 | 0 | 48 | +0.0% | +2.4% | failed |
| alltools | +0.0% | +9.1% | -8.1 to +25.1% | 0 / 0 | 0 | 48 | +0.0% | +9.1% | failed |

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
