# Free generation with prefix reuse off

Profile `guided`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 480 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

**Wire** asks for the two-letter code before the separator and gives a short format example. **Brief** and **bare** use the same guidance adapted to their replies. **Plain** uses the original menu and **skill** prepends the entire skill to that original. No output masks are used.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 66/96 | 58 | 0 | 154 | 50 | 18,828 | 0 | 944 | 19,772 | 147.34 | 1.536 / 3.032 / 4.130 |
| bare | 46/96 | 68 | 0 | 164 | 30 | 18,794 | 0 | 848 | 19,642 | 141.02 | 1.479 / 2.828 / 4.370 |
| plain | 44/96 | 52 | 0 | 148 | 32 | 16,196 | 0 | 878 | 17,074 | 135.51 | 1.421 / 2.954 / 3.743 |
| skill | 78/96 | 8 | 2 | 104 | 64 | 20,382 | 0 | 228 | 20,610 | 58.48 | 0.536 / 1.141 / 3.185 |
| wire | 62/96 | 36 | 0 | 132 | 46 | 14,594 | 0 | 548 | 15,142 | 99.85 | 0.634 / 2.307 / 3.049 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +23.4% | +32.2% | +16.7 to +45.6% | 18 / 14 | 2 | 48 | +22.0% | +29.8% | failed |
| bare | +22.9% | +29.2% | +17.6 to +39.9% | 6 / 22 | 0 | 40 | +23.5% | +27.4% | failed |
| plain | +11.3% | +26.3% | +5.1 to +43.4% | 18 / 36 | 2 | 26 | -15.6% | -24.6% | failed |
| skill | +26.5% | -70.7% | -109.7 to -32.9% | 22 / 6 | 10 | 56 | +32.2% | -39.5% | failed |

## absent

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 16/16 | 0 | 0 | 16 | 0 | 1,748 | 0 | 32 | 1,780 | 9.37 | 0.521 / 1.571 / 1.571 |
| bare | 16/16 | 0 | 0 | 16 | 0 | 1,620 | 0 | 32 | 1,652 | 7.61 | 0.471 / 0.905 / 0.905 |
| plain | 12/16 | 4 | 0 | 20 | 0 | 2,086 | 0 | 72 | 2,158 | 13.41 | 0.514 / 2.480 / 2.480 |
| skill | 14/16 | 0 | 2 | 16 | 0 | 3,064 | 0 | 32 | 3,096 | 7.12 | 0.421 / 0.602 / 0.602 |
| wire | 16/16 | 0 | 0 | 16 | 0 | 1,632 | 0 | 32 | 1,664 | 7.15 | 0.451 / 0.686 / 0.686 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +6.5% | +23.7% | +1.3 to +39.4% | 0 / 0 | 0 | 16 | +6.5% | +23.7% | positive |
| bare | -0.7% | +6.0% | -16.2 to +23.8% | 0 / 0 | 0 | 16 | -0.7% | +6.0% | failed |
| plain | +22.9% | +46.7% | -4.6 to +66.4% | 0 / 4 | 0 | 12 | -6.1% | +3.7% | failed |
| skill | +46.3% | -0.5% | -11.8 to +10.5% | 0 / 2 | 0 | 14 | +46.2% | -1.7% | failed |

## help

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 22/40 | 38 | 0 | 78 | 22 | 9,176 | 0 | 492 | 9,668 | 73.72 | 1.683 / 2.731 / 2.879 |
| bare | 8/40 | 38 | 0 | 78 | 8 | 8,566 | 0 | 492 | 9,058 | 76.20 | 1.826 / 3.182 / 4.370 |
| plain | 14/40 | 26 | 0 | 66 | 14 | 6,754 | 0 | 368 | 7,122 | 56.41 | 1.607 / 2.400 / 2.798 |
| skill | 30/40 | 8 | 0 | 48 | 30 | 9,132 | 0 | 114 | 9,246 | 29.51 | 0.569 / 1.253 / 3.185 |
| wire | 12/40 | 30 | 0 | 70 | 12 | 7,638 | 0 | 392 | 8,030 | 65.15 | 1.740 / 2.643 / 3.049 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +16.9% | +11.6% | -7.9 to +28.9% | 14 / 4 | 0 | 8 | +33.8% | +37.2% | failed |
| bare | +11.3% | +14.5% | +2.1 to +27.4% | 2 / 6 | 0 | 6 | +17.9% | +8.9% | failed |
| plain | -12.7% | -15.5% | -58.5 to +12.9% | 12 / 10 | 2 | 2 | -136.8% | -284.1% | failed |
| skill | +13.2% | -120.7% | -203.8 to -49.0% | 20 / 2 | 6 | 10 | +3.5% | -135.6% | failed |

## source

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 28/40 | 20 | 0 | 60 | 28 | 7,904 | 0 | 420 | 8,324 | 64.25 | 0.929 / 3.520 / 4.130 |
| bare | 22/40 | 30 | 0 | 70 | 22 | 8,608 | 0 | 324 | 8,932 | 57.20 | 1.254 / 2.723 / 3.165 |
| plain | 18/40 | 22 | 0 | 62 | 18 | 7,356 | 0 | 438 | 7,794 | 65.69 | 1.881 / 3.283 / 3.743 |
| skill | 34/40 | 0 | 0 | 40 | 34 | 8,186 | 0 | 82 | 8,268 | 21.86 | 0.534 / 0.837 / 0.869 |
| wire | 34/40 | 6 | 0 | 46 | 34 | 5,324 | 0 | 124 | 5,448 | 27.55 | 0.590 / 1.334 / 1.864 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +34.6% | +57.1% | +35.9 to +69.8% | 4 / 10 | 2 | 24 | +22.8% | +27.9% | failed |
| bare | +39.0% | +51.8% | +33.5 to +63.6% | 4 / 16 | 0 | 18 | +36.0% | +41.3% | failed |
| plain | +30.1% | +58.1% | +40.0 to +69.1% | 6 / 22 | 0 | 12 | -5.1% | -11.9% | failed |
| skill | +34.1% | -26.0% | -58.4 to -1.1% | 2 / 2 | 4 | 32 | +35.0% | -23.9% | failed |

## Regressions against terse verbs

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`help-00/c0:baseline-first`, `help-00/c0:candidate-first`, `help-07/c0:candidate-first`, `help-07/c0:baseline-first`, `help-10/c0:candidate-first`, `help-10/c0:baseline-first`, `help-13/c0:candidate-first`, `help-13/c0:baseline-first`, `help-14/c0:baseline-first`, `help-14/c0:candidate-first`, `help-15/c0:baseline-first`, `help-15/c0:candidate-first`, `help-16/c0:baseline-first`, `help-16/c0:candidate-first`, `source-08/c0:candidate-first`, `source-08/c0:baseline-first`, `source-11/c0:candidate-first`, `source-11/c0:baseline-first`

**Gained successes**

`help-01/c0:candidate-first`, `help-01/c0:baseline-first`, `help-19/c0:baseline-first`, `help-19/c0:candidate-first`, `source-01/c0:baseline-first`, `source-01/c0:candidate-first`, `source-02/c0:baseline-first`, `source-02/c0:candidate-first`, `source-14/c0:candidate-first`, `source-14/c0:baseline-first`, `source-16/c0:candidate-first`, `source-16/c0:baseline-first`, `source-19/c0:candidate-first`, `source-19/c0:baseline-first`

**Extra turns at equal or better outcomes**

`source-04/c0:candidate-first`, `source-04/c0:baseline-first`

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
