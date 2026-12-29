# Constrained generation with prefix reuse off

Profile `grids`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 576 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The candidate **wire** chooses a reversible ID-keyed column encoding, ordinary columns or the original. **brief** is minified row JSON. Compare with ordinary columns, CSV, official TOON and Caveman Engine. All representations were prepared before timing. The clock measures the local model decision and validation only.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 96/96 | 0 | 0 | 96 | 0 | 69,282 | 0 | 192 | 69,474 | 111.20 | 1.082 / 2.040 / 2.490 |
| columns | 94/96 | 0 | 2 | 96 | 0 | 44,826 | 0 | 192 | 45,018 | 79.67 | 0.756 / 1.492 / 2.039 |
| csv | 96/96 | 0 | 0 | 96 | 0 | 41,820 | 0 | 192 | 42,012 | 78.15 | 0.727 / 1.419 / 2.555 |
| toon | 96/96 | 0 | 0 | 96 | 0 | 44,028 | 0 | 192 | 44,220 | 84.95 | 0.750 / 1.598 / 3.522 |
| engine | 96/96 | 0 | 0 | 96 | 0 | 69,282 | 0 | 192 | 69,474 | 107.93 | 1.020 / 2.113 / 2.849 |
| wire | 50/96 | 0 | 16 | 96 | 0 | 29,476 | 0 | 192 | 29,668 | 72.37 | 0.688 / 1.316 / 2.196 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +57.3% | +34.9% | +28.0 to +41.3% | 46 / 0 | 0 | 50 | +63.5% | +36.9% | failed |
| columns | +34.1% | +9.2% | +0.4 to +17.5% | 44 / 0 | 0 | 50 | +44.8% | +17.0% | failed |
| csv | +29.4% | +7.4% | -2.5 to +17.0% | 46 / 0 | 0 | 50 | +41.3% | +12.9% | failed |
| toon | +32.9% | +14.8% | +4.0 to +23.7% | 46 / 0 | 0 | 50 | +44.1% | +16.8% | failed |
| engine | +57.3% | +33.0% | +24.9 to +40.2% | 46 / 0 | 0 | 50 | +63.5% | +36.3% | failed |

## builds

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 16,844 | 0 | 48 | 16,892 | 27.20 | 1.071 / 2.153 / 2.490 |
| columns | 24/24 | 0 | 0 | 24 | 0 | 11,660 | 0 | 48 | 11,708 | 20.30 | 0.814 / 1.293 / 1.359 |
| csv | 24/24 | 0 | 0 | 24 | 0 | 10,652 | 0 | 48 | 10,700 | 20.99 | 0.801 / 1.181 / 2.423 |
| toon | 24/24 | 0 | 0 | 24 | 0 | 11,204 | 0 | 48 | 11,252 | 20.75 | 0.738 / 1.511 / 2.057 |
| engine | 24/24 | 0 | 0 | 24 | 0 | 16,844 | 0 | 48 | 16,892 | 30.08 | 1.164 / 2.312 / 2.429 |
| wire | 22/24 | 0 | 0 | 24 | 0 | 4,646 | 0 | 48 | 4,694 | 16.98 | 0.710 / 0.982 / 1.175 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +72.2% | +37.6% | +20.1 to +49.6% | 2 / 0 | 0 | 22 | +71.9% | +35.4% | failed |
| columns | +59.9% | +16.3% | +4.5 to +28.3% | 2 / 0 | 0 | 22 | +59.4% | +15.2% | failed |
| csv | +56.1% | +19.1% | +3.8 to +33.8% | 2 / 0 | 0 | 22 | +55.6% | +18.5% | failed |
| toon | +58.3% | +18.1% | -5.5 to +33.9% | 2 / 0 | 0 | 22 | +57.8% | +15.6% | failed |
| engine | +72.2% | +43.5% | +31.1 to +52.7% | 2 / 0 | 0 | 22 | +71.9% | +42.9% | failed |

## delivery

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 18,080 | 0 | 48 | 18,128 | 29.02 | 1.053 / 2.040 / 2.166 |
| columns | 24/24 | 0 | 0 | 24 | 0 | 11,648 | 0 | 48 | 11,696 | 21.21 | 0.736 / 1.494 / 1.617 |
| csv | 24/24 | 0 | 0 | 24 | 0 | 11,368 | 0 | 48 | 11,416 | 19.15 | 0.652 / 1.163 / 2.555 |
| toon | 24/24 | 0 | 0 | 24 | 0 | 11,920 | 0 | 48 | 11,968 | 21.80 | 0.811 / 1.583 / 1.957 |
| engine | 24/24 | 0 | 0 | 24 | 0 | 18,080 | 0 | 48 | 18,128 | 26.78 | 1.031 / 2.113 / 2.354 |
| wire | 16/24 | 0 | 6 | 24 | 0 | 5,208 | 0 | 48 | 5,256 | 13.64 | 0.532 / 0.957 / 1.005 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +71.0% | +53.0% | +44.5 to +60.1% | 8 / 0 | 0 | 16 | +71.2% | +52.6% | failed |
| columns | +55.1% | +35.7% | +24.8 to +44.8% | 8 / 0 | 0 | 16 | +55.3% | +39.8% | failed |
| csv | +54.0% | +28.8% | +13.4 to +42.7% | 8 / 0 | 0 | 16 | +54.2% | +33.5% | failed |
| toon | +56.1% | +37.4% | +25.1 to +47.6% | 8 / 0 | 0 | 16 | +56.4% | +39.9% | failed |
| engine | +71.0% | +49.1% | +37.8 to +57.3% | 8 / 0 | 0 | 16 | +71.2% | +50.0% | failed |

## metrics

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 20,752 | 0 | 48 | 20,800 | 31.46 | 1.189 / 2.010 / 2.292 |
| columns | 24/24 | 0 | 0 | 24 | 0 | 13,528 | 0 | 48 | 13,576 | 21.39 | 0.817 / 1.141 / 2.039 |
| csv | 24/24 | 0 | 0 | 24 | 0 | 12,928 | 0 | 48 | 12,976 | 22.11 | 0.909 / 1.419 / 1.510 |
| toon | 24/24 | 0 | 0 | 24 | 0 | 13,480 | 0 | 48 | 13,528 | 22.41 | 0.760 / 1.598 / 2.140 |
| engine | 24/24 | 0 | 0 | 24 | 0 | 20,752 | 0 | 48 | 20,800 | 29.72 | 1.178 / 1.875 / 2.849 |
| wire | 8/24 | 0 | 4 | 24 | 0 | 12,976 | 0 | 48 | 13,024 | 23.22 | 0.964 / 1.351 / 1.401 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +37.4% | +26.2% | +15.8 to +34.2% | 16 / 0 | 0 | 8 | +38.0% | +29.4% | failed |
| columns | +4.1% | -8.5% | -22.1 to +1.8% | 16 / 0 | 0 | 8 | +4.1% | -2.3% | failed |
| csv | -0.4% | -5.0% | -18.2 to +6.3% | 16 / 0 | 0 | 8 | -0.3% | -6.1% | failed |
| toon | +3.7% | -3.6% | -23.6 to +11.0% | 16 / 0 | 0 | 8 | +3.8% | +3.0% | failed |
| engine | +37.4% | +21.9% | +13.5 to +29.9% | 16 / 0 | 0 | 8 | +38.0% | +18.2% | failed |

## staff

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 0 | 13,606 | 0 | 48 | 13,654 | 23.53 | 0.881 / 1.882 / 1.901 |
| columns | 22/24 | 0 | 2 | 24 | 0 | 7,990 | 0 | 48 | 8,038 | 16.77 | 0.649 / 1.337 / 1.509 |
| csv | 24/24 | 0 | 0 | 24 | 0 | 6,872 | 0 | 48 | 6,920 | 15.90 | 0.582 / 1.029 / 1.535 |
| toon | 24/24 | 0 | 0 | 24 | 0 | 7,424 | 0 | 48 | 7,472 | 20.00 | 0.661 / 1.555 / 3.522 |
| engine | 24/24 | 0 | 0 | 24 | 0 | 13,606 | 0 | 48 | 13,654 | 21.34 | 0.857 / 1.530 / 1.821 |
| wire | 4/24 | 0 | 6 | 24 | 0 | 6,646 | 0 | 48 | 6,694 | 18.52 | 0.636 / 1.764 / 2.196 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +51.0% | +21.3% | +6.3 to +36.0% | 20 / 0 | 0 | 4 | +49.9% | -1.0% | failed |
| columns | +16.7% | -10.4% | -29.1 to +7.3% | 18 / 0 | 0 | 4 | +16.3% | -23.6% | failed |
| csv | +3.3% | -16.5% | -44.6 to +3.9% | 20 / 0 | 0 | 4 | +3.2% | -88.5% | failed |
| toon | +10.4% | +7.4% | -19.6 to +25.4% | 20 / 0 | 0 | 4 | +10.3% | -51.8% | failed |
| engine | +51.0% | +13.2% | -17.4 to +35.1% | 20 / 0 | 0 | 4 | +49.9% | -42.5% | failed |

## Regressions against unfiltered results

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`builds-02/c0:candidate-first`, `builds-02/c0:baseline-first`, `delivery-02/c0:candidate-first`, `delivery-02/c0:baseline-first`, `delivery-03/c0:baseline-first`, `delivery-03/c0:candidate-first`, `delivery-07/c0:baseline-first`, `delivery-07/c0:candidate-first`, `delivery-11/c0:baseline-first`, `delivery-11/c0:candidate-first`, `metrics-00/c0:candidate-first`, `metrics-00/c0:baseline-first`, `metrics-01/c0:baseline-first`, `metrics-01/c0:candidate-first`, `metrics-03/c0:baseline-first`, `metrics-03/c0:candidate-first`, `metrics-04/c0:candidate-first`, `metrics-04/c0:baseline-first`, `metrics-06/c0:candidate-first`, `metrics-06/c0:baseline-first`, `metrics-07/c0:baseline-first`, `metrics-07/c0:candidate-first`, `metrics-08/c0:baseline-first`, `metrics-08/c0:candidate-first`, `metrics-10/c0:candidate-first`, `metrics-10/c0:baseline-first`, `staff-00/c0:candidate-first`, `staff-00/c0:baseline-first`, `staff-02/c0:candidate-first`, `staff-02/c0:baseline-first`, `staff-03/c0:baseline-first`, `staff-03/c0:candidate-first`, `staff-05/c0:baseline-first`, `staff-05/c0:candidate-first`, `staff-06/c0:baseline-first`, `staff-06/c0:candidate-first`, `staff-07/c0:baseline-first`, `staff-07/c0:candidate-first`, `staff-08/c0:baseline-first`, `staff-08/c0:candidate-first`, `staff-09/c0:baseline-first`, `staff-09/c0:candidate-first`, `staff-10/c0:candidate-first`, `staff-10/c0:baseline-first`, `staff-11/c0:baseline-first`, `staff-11/c0:candidate-first`

**Gained successes**

None

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

`delivery-03/c0:baseline-first`, `delivery-03/c0:candidate-first`, `delivery-07/c0:baseline-first`, `delivery-07/c0:candidate-first`, `delivery-11/c0:baseline-first`, `delivery-11/c0:candidate-first`, `metrics-03/c0:baseline-first`, `metrics-03/c0:candidate-first`, `metrics-07/c0:baseline-first`, `metrics-07/c0:candidate-first`, `staff-03/c0:baseline-first`, `staff-03/c0:candidate-first`, `staff-07/c0:baseline-first`, `staff-07/c0:candidate-first`, `staff-11/c0:baseline-first`, `staff-11/c0:candidate-first`

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
