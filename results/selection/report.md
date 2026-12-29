# Constrained generation with prefix reuse off

Profile `selection`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 480 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The candidate **wire** copies a fixed two-letter command beside an offered file or help topic. **bare** copies just the uppercase item ID. The other controls use terse verbs, English or JSON. All five may decline. An absent target requires a hold.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 96/96 | 0 | 0 | 96 | 80 | 11,794 | 0 | 448 | 12,242 | 107.58 | 1.087 / 1.732 / 2.201 |
| json | 90/96 | 0 | 6 | 96 | 80 | 15,442 | 0 | 920 | 16,362 | 141.66 | 1.450 / 2.035 / 2.398 |
| brief | 92/96 | 0 | 4 | 96 | 80 | 10,354 | 0 | 276 | 10,630 | 67.33 | 0.647 / 1.160 / 1.873 |
| bare | 94/96 | 0 | 2 | 96 | 80 | 9,682 | 0 | 192 | 9,874 | 63.00 | 0.603 / 1.170 / 1.606 |
| wire | 96/96 | 0 | 0 | 96 | 80 | 9,706 | 0 | 192 | 9,898 | 55.54 | 0.549 / 1.003 / 1.429 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | +19.1% | +48.4% | +42.1 to +54.4% | 0 / 0 | 0 | 96 | +19.1% | +48.4% | positive |
| json | +39.5% | +60.8% | +56.3 to +65.1% | 0 / 6 | 0 | 90 | +39.6% | +59.6% | positive |
| brief | +6.9% | +17.5% | +6.1 to +27.3% | 0 / 4 | 0 | 92 | +6.9% | +14.6% | positive |
| bare | -0.2% | +11.8% | +0.7 to +21.6% | 0 / 2 | 0 | 94 | -0.2% | +12.1% | failed |

## absent

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 16/16 | 0 | 0 | 16 | 0 | 1,892 | 0 | 48 | 1,940 | 22.12 | 1.498 / 2.053 / 2.053 |
| json | 10/16 | 0 | 6 | 16 | 0 | 2,500 | 0 | 120 | 2,620 | 25.39 | 1.599 / 2.025 / 2.025 |
| brief | 12/16 | 0 | 4 | 16 | 0 | 1,652 | 0 | 36 | 1,688 | 9.94 | 0.515 / 1.299 / 1.299 |
| bare | 14/16 | 0 | 2 | 16 | 0 | 1,540 | 0 | 32 | 1,572 | 8.36 | 0.486 / 1.021 / 1.021 |
| wire | 16/16 | 0 | 0 | 16 | 0 | 1,544 | 0 | 32 | 1,576 | 9.03 | 0.430 / 1.021 / 1.021 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | +18.8% | +59.2% | +44.7 to +70.8% | 0 / 0 | 0 | 16 | +18.8% | +59.2% | positive |
| json | +39.8% | +64.4% | +55.1 to +73.6% | 0 / 6 | 0 | 10 | +41.2% | +56.8% | positive |
| brief | +6.6% | +9.2% | -49.0 to +45.4% | 0 / 4 | 0 | 12 | +6.7% | -27.3% | failed |
| bare | -0.3% | -8.0% | -44.2 to +25.3% | 0 / 2 | 0 | 14 | -0.3% | -7.8% | failed |

## help

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 40/40 | 0 | 0 | 40 | 40 | 4,616 | 0 | 200 | 4,816 | 43.66 | 1.050 / 1.571 / 1.811 |
| json | 40/40 | 0 | 0 | 40 | 40 | 6,136 | 0 | 400 | 6,536 | 53.04 | 1.325 / 1.849 / 2.043 |
| brief | 40/40 | 0 | 0 | 40 | 40 | 4,016 | 0 | 120 | 4,136 | 35.28 | 0.891 / 1.206 / 1.873 |
| bare | 40/40 | 0 | 0 | 40 | 40 | 3,736 | 0 | 80 | 3,816 | 28.51 | 0.709 / 1.023 / 1.606 |
| wire | 40/40 | 0 | 0 | 40 | 40 | 3,746 | 0 | 80 | 3,826 | 25.06 | 0.644 / 0.989 / 1.429 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | +20.6% | +42.6% | +33.2 to +52.4% | 0 / 0 | 0 | 40 | +20.6% | +42.6% | positive |
| json | +41.5% | +52.8% | +45.1 to +60.3% | 0 / 0 | 0 | 40 | +41.5% | +52.8% | positive |
| brief | +7.5% | +29.0% | +18.4 to +39.2% | 0 / 0 | 0 | 40 | +7.5% | +29.0% | positive |
| bare | -0.3% | +12.1% | -1.9 to +25.1% | 0 / 0 | 0 | 40 | -0.3% | +12.1% | failed |

## source

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 40/40 | 0 | 0 | 40 | 40 | 5,286 | 0 | 200 | 5,486 | 41.80 | 1.045 / 1.443 / 2.201 |
| json | 40/40 | 0 | 0 | 40 | 40 | 6,806 | 0 | 400 | 7,206 | 63.24 | 1.618 / 2.097 / 2.398 |
| brief | 40/40 | 0 | 0 | 40 | 40 | 4,686 | 0 | 120 | 4,806 | 22.11 | 0.544 / 0.921 / 1.069 |
| bare | 40/40 | 0 | 0 | 40 | 40 | 4,406 | 0 | 80 | 4,486 | 26.13 | 0.582 / 1.274 / 1.535 |
| wire | 40/40 | 0 | 0 | 40 | 40 | 4,416 | 0 | 80 | 4,496 | 21.45 | 0.509 / 0.956 / 1.023 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | +18.0% | +48.7% | +38.5 to +57.6% | 0 / 0 | 0 | 40 | +18.0% | +48.7% | positive |
| json | +37.6% | +66.1% | +60.4 to +71.4% | 0 / 0 | 0 | 40 | +37.6% | +66.1% | positive |
| brief | +6.5% | +3.0% | -14.2 to +17.9% | 0 / 0 | 0 | 40 | +6.5% | +3.0% | inconclusive |
| bare | -0.2% | +17.9% | +0.6 to +32.0% | 0 / 0 | 0 | 40 | -0.2% | +17.9% | failed |

## Regressions against terse verbs

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

None

**Gained successes**

`absent-04/c0:candidate-first`, `absent-04/c0:baseline-first`, `absent-05/c0:baseline-first`, `absent-05/c0:candidate-first`

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
