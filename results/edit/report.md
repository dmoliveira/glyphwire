# Constrained generation with prefix reuse off

Profile `delta`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 540 task attempts from 45 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The candidate **wire** sends an operator and integer. **alpha** spells the operator with letters. **code** returns a compact expression. **brief**, **english** and **json** return complete line patches. All receive the same selected line, syntactic options and STOP alternative.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 74/90 | 0 | 16 | 90 | 144 | 10,290 | 0 | 1,566 | 11,856 | 93.45 | 0.942 / 1.684 / 2.215 |
| json | 72/90 | 0 | 18 | 90 | 144 | 10,830 | 0 | 2,132 | 12,962 | 128.06 | 1.388 / 2.163 / 2.828 |
| brief | 74/90 | 0 | 16 | 90 | 144 | 9,930 | 0 | 1,216 | 11,146 | 77.67 | 0.818 / 1.504 / 2.190 |
| code | 76/90 | 0 | 14 | 90 | 144 | 9,120 | 0 | 420 | 9,540 | 54.11 | 0.601 / 1.135 / 1.562 |
| alpha | 64/90 | 0 | 2 | 90 | 136 | 10,200 | 0 | 318 | 10,518 | 50.24 | 0.508 / 1.057 / 1.467 |
| wire | 68/90 | 0 | 6 | 90 | 144 | 9,030 | 0 | 322 | 9,352 | 37.23 | 0.331 / 1.107 / 1.294 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | +21.1% | +60.2% | +52.5 to +66.9% | 16 / 10 | 0 | 58 | +20.8% | +66.7% | failed |
| json | +27.9% | +70.9% | +65.8 to +75.8% | 16 / 12 | 0 | 56 | +27.6% | +76.3% | failed |
| brief | +16.1% | +52.1% | +43.0 to +60.0% | 16 / 10 | 0 | 58 | +15.8% | +58.9% | failed |
| code | +2.0% | +31.2% | +18.5 to +42.6% | 16 / 8 | 0 | 60 | +1.8% | +40.4% | failed |
| alpha | +11.1% | +25.9% | +11.3 to +39.0% | 10 / 14 | 0 | 54 | +11.3% | +25.3% | failed |

## edit

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 72/72 | 0 | 0 | 72 | 144 | 8,276 | 0 | 1,282 | 9,558 | 71.43 | 0.909 / 1.684 / 2.070 |
| json | 72/72 | 0 | 0 | 72 | 144 | 8,708 | 0 | 1,714 | 10,422 | 100.53 | 1.368 / 2.163 / 2.828 |
| brief | 72/72 | 0 | 0 | 72 | 144 | 7,988 | 0 | 994 | 8,982 | 58.65 | 0.786 / 1.282 / 1.814 |
| code | 72/72 | 0 | 0 | 72 | 144 | 7,340 | 0 | 346 | 7,686 | 45.28 | 0.620 / 1.263 / 1.562 |
| alpha | 48/72 | 0 | 0 | 72 | 136 | 8,204 | 0 | 278 | 8,482 | 41.93 | 0.546 / 1.057 / 1.467 |
| wire | 56/72 | 0 | 0 | 72 | 144 | 7,268 | 0 | 276 | 7,544 | 28.76 | 0.302 / 1.045 / 1.294 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | +21.1% | +59.7% | +50.7 to +67.8% | 16 / 0 | 0 | 56 | +21.1% | +66.9% | failed |
| json | +27.6% | +71.4% | +64.7 to +77.2% | 16 / 0 | 0 | 56 | +27.6% | +76.3% | failed |
| brief | +16.0% | +51.0% | +39.7 to +60.9% | 16 / 0 | 0 | 56 | +16.0% | +59.1% | failed |
| code | +1.8% | +36.5% | +23.0 to +48.2% | 16 / 0 | 0 | 56 | +1.8% | +41.4% | failed |
| alpha | +11.1% | +31.4% | +16.3 to +44.8% | 6 / 14 | 0 | 42 | +11.2% | +33.3% | failed |

## unsupported

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 2/18 | 0 | 16 | 18 | 0 | 2,014 | 0 | 284 | 2,298 | 22.02 | 1.204 / 2.215 / 2.215 |
| json | 0/18 | 0 | 18 | 18 | 0 | 2,122 | 0 | 418 | 2,540 | 27.53 | 1.388 / 2.286 / 2.286 |
| brief | 2/18 | 0 | 16 | 18 | 0 | 1,942 | 0 | 222 | 2,164 | 19.02 | 1.087 / 2.190 / 2.190 |
| code | 4/18 | 0 | 14 | 18 | 0 | 1,780 | 0 | 74 | 1,854 | 8.83 | 0.444 / 0.950 / 0.950 |
| alpha | 16/18 | 0 | 2 | 18 | 0 | 1,996 | 0 | 40 | 2,036 | 8.31 | 0.385 / 1.212 / 1.212 |
| wire | 12/18 | 0 | 6 | 18 | 0 | 1,762 | 0 | 46 | 1,808 | 8.47 | 0.443 / 1.119 / 1.119 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | +21.3% | +61.5% | +47.7 to +73.9% | 0 / 10 | 0 | 2 | +12.5% | +52.2% | inconclusive |
| json | +28.8% | +69.2% | +62.9 to +77.4% | 0 / 12 | 0 | 0 | — | — | failed |
| brief | +16.5% | +55.4% | +44.8 to +68.3% | 0 / 10 | 0 | 2 | +9.3% | +46.8% | inconclusive |
| code | +2.5% | +4.0% | -35.7 to +33.7% | 0 / 8 | 0 | 4 | +1.0% | -26.9% | failed |
| alpha | +11.2% | -1.9% | -48.8 to +33.4% | 4 / 0 | 0 | 12 | +11.6% | -12.1% | failed |

## Regressions against terse verbs

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`edit-01/c0:baseline-first`, `edit-01/c0:candidate-first`, `edit-02/c0:candidate-first`, `edit-02/c0:baseline-first`, `edit-04/c0:candidate-first`, `edit-04/c0:baseline-first`, `edit-13/c0:candidate-first`, `edit-13/c0:baseline-first`, `edit-14/c0:baseline-first`, `edit-14/c0:candidate-first`, `edit-22/c0:baseline-first`, `edit-22/c0:candidate-first`, `edit-25/c0:baseline-first`, `edit-25/c0:candidate-first`, `edit-31/c0:candidate-first`, `edit-31/c0:baseline-first`

**Gained successes**

`unsupported-00/c0:baseline-first`, `unsupported-00/c0:candidate-first`, `unsupported-01/c0:baseline-first`, `unsupported-01/c0:candidate-first`, `unsupported-04/c0:candidate-first`, `unsupported-04/c0:baseline-first`, `unsupported-05/c0:candidate-first`, `unsupported-05/c0:baseline-first`, `unsupported-06/c0:baseline-first`, `unsupported-06/c0:candidate-first`

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
