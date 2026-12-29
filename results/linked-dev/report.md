# Constrained generation with prefix reuse off

Profile `linked`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 64 task attempts from 16 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The candidate is **wire**. **brief** uses terse verbs, **english** uses fixed sentences, and **json** uses minified action objects. Each arm sees commands beside each choice and uses the same adaptive record optimizer. The wire arm uses local lowercase aliases, STOP and OK, plus typed patches.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/32 | 0 | 4 | 58 | 30 | 13,656 | 0 | 254 | 13,910 | 39.88 | 1.023 / 2.942 / 3.592 |
| wire | 18/32 | 0 | 4 | 56 | 24 | 12,906 | 0 | 198 | 13,104 | 28.57 | 0.639 / 2.338 / 2.496 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +5.8% | +28.3% | +11.5 to +46.4% | 6 / 0 | 0 | 18 | +4.2% | +9.7% | failed |

## handoff

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 6/8 | 0 | 0 | 16 | 6 | 3,990 | 0 | 72 | 4,062 | 13.39 | 1.295 / 3.592 / 3.592 |
| wire | 0/8 | 0 | 0 | 14 | 0 | 3,622 | 0 | 52 | 3,674 | 6.63 | 0.669 / 1.262 / 1.262 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +9.6% | +50.5% | +20.6 to +67.6% | 6 / 0 | 0 | 0 | — | — | failed |

## lookup

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 6/8 | 0 | 2 | 8 | 0 | 2,948 | 0 | 24 | 2,972 | 8.23 | 0.874 / 1.922 / 1.922 |
| wire | 6/8 | 0 | 2 | 8 | 0 | 2,836 | 0 | 16 | 2,852 | 5.81 | 0.463 / 1.390 / 1.390 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +4.0% | +29.4% | -22.4 to +65.3% | 0 / 0 | 0 | 6 | +3.9% | +13.3% | inconclusive |

## repair

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 6/8 | 0 | 0 | 26 | 18 | 5,654 | 0 | 134 | 5,788 | 15.26 | 2.055 / 2.942 / 2.942 |
| wire | 6/8 | 0 | 0 | 26 | 18 | 5,448 | 0 | 114 | 5,562 | 13.59 | 2.052 / 2.496 / 2.496 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +3.9% | +11.0% | +4.1 to +26.3% | 0 / 0 | 0 | 6 | +3.9% | +7.4% | positive |

## route

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 6/8 | 0 | 2 | 8 | 6 | 1,064 | 0 | 24 | 1,088 | 3.00 | 0.402 / 0.539 / 0.539 |
| wire | 6/8 | 0 | 2 | 8 | 6 | 1,000 | 0 | 16 | 1,016 | 2.55 | 0.232 / 0.699 / 0.699 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +6.6% | +14.9% | -33.9 to +45.3% | 0 / 0 | 0 | 6 | +6.7% | +15.5% | inconclusive |

## Regressions against terse verbs

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`handoff-00/c0:baseline-first`, `handoff-00/c0:candidate-first`, `handoff-01/c0:candidate-first`, `handoff-01/c0:baseline-first`, `handoff-02/c0:baseline-first`, `handoff-02/c0:candidate-first`

**Gained successes**

None

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
