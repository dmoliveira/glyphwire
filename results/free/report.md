# Free generation with prefix reuse off

Profile `combined`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 80 task attempts from 20 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The candidate is **wire**. **brief** uses terse verbs, **english** uses fixed sentences, and **json** uses minified action objects. Each arm sees commands beside each choice and uses the same adaptive record optimizer. The wire arm uses local lowercase aliases, STOP and OK, plus typed patches.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 16/40 | 24 | 2 | 70 | 10 | 14,916 | 0 | 370 | 15,286 | 33.70 | 0.804 / 1.669 / 2.480 |
| wire | 28/40 | 4 | 2 | 68 | 28 | 14,248 | 0 | 234 | 14,482 | 25.35 | 0.420 / 1.648 / 1.834 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +5.3% | +24.8% | -12.9 to +50.2% | 6 / 18 | 6 | 10 | +32.9% | -1.6% | failed |

## handoff

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 6/10 | 4 | 0 | 20 | 6 | 4,748 | 0 | 174 | 4,922 | 13.20 | 1.031 / 2.480 / 2.480 |
| wire | 4/10 | 2 | 0 | 18 | 4 | 3,718 | 0 | 74 | 3,792 | 7.37 | 0.592 / 1.179 / 1.179 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +23.0% | +44.2% | +0.2 to +68.1% | 6 / 4 | 0 | 0 | — | — | failed |

## lookup

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 2/10 | 8 | 2 | 18 | 0 | 6,120 | 0 | 78 | 6,198 | 8.90 | 0.852 / 1.325 / 1.325 |
| wire | 8/10 | 0 | 2 | 10 | 0 | 3,318 | 0 | 20 | 3,338 | 4.11 | 0.356 / 0.926 / 0.926 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +46.1% | +53.9% | +36.7 to +68.7% | 0 / 6 | 0 | 2 | +54.0% | +28.9% | inconclusive |

## repair

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 0/10 | 10 | 0 | 20 | 0 | 2,396 | 0 | 62 | 2,458 | 7.20 | 0.728 / 0.859 / 0.859 |
| wire | 6/10 | 2 | 0 | 30 | 18 | 5,962 | 0 | 120 | 6,082 | 10.72 | 1.349 / 1.834 / 1.834 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | -147.4% | -48.9% | -129.4 to +32.9% | 0 / 6 | 6 | 0 | — | — | failed |

## route

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 8/10 | 2 | 0 | 12 | 4 | 1,652 | 0 | 56 | 1,708 | 4.40 | 0.312 / 1.128 / 1.128 |
| wire | 10/10 | 0 | 0 | 10 | 6 | 1,250 | 0 | 20 | 1,270 | 3.15 | 0.241 / 0.527 / 0.527 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +25.6% | +28.3% | -46.5 to +68.7% | 0 / 2 | 0 | 8 | +6.2% | -26.2% | failed |

## Regressions against terse verbs

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`handoff-13/c0:candidate-first`, `handoff-13/c0:baseline-first`, `handoff-14/c0:baseline-first`, `handoff-14/c0:candidate-first`, `handoff-15/c0:candidate-first`, `handoff-15/c0:baseline-first`

**Gained successes**

`handoff-12/c0:baseline-first`, `handoff-12/c0:candidate-first`, `handoff-16/c0:candidate-first`, `handoff-16/c0:baseline-first`, `lookup-12/c0:candidate-first`, `lookup-12/c0:baseline-first`, `lookup-14/c0:baseline-first`, `lookup-14/c0:candidate-first`, `lookup-16/c0:candidate-first`, `lookup-16/c0:baseline-first`, `repair-12/c0:candidate-first`, `repair-12/c0:baseline-first`, `repair-14/c0:baseline-first`, `repair-14/c0:candidate-first`, `repair-15/c0:baseline-first`, `repair-15/c0:candidate-first`, `route-14/c0:baseline-first`, `route-14/c0:candidate-first`

**Extra turns at equal or better outcomes**

`repair-12/c0:candidate-first`, `repair-12/c0:baseline-first`, `repair-14/c0:baseline-first`, `repair-14/c0:candidate-first`, `repair-15/c0:baseline-first`, `repair-15/c0:candidate-first`

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
