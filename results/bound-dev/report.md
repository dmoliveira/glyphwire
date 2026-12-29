# Constrained generation with prefix reuse off

Profile `bound`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 64 task attempts from 16 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The candidate is **wire**. **brief** uses terse verbs, **english** uses fixed sentences, and **json** uses minified action objects. Each arm sees commands beside each choice and uses the same adaptive record optimizer. The wire arm uses local lowercase aliases, STOP and OK, plus typed patches.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 20/32 | 0 | 4 | 62 | 32 | 14,030 | 0 | 286 | 14,316 | 33.53 | 0.677 / 2.603 / 2.755 |
| wire | 14/32 | 0 | 2 | 52 | 20 | 10,406 | 0 | 190 | 10,596 | 34.19 | 0.993 / 2.383 / 2.783 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +26.0% | -2.0% | -33.7 to +20.2% | 12 / 6 | 2 | 8 | +5.0% | -33.3% | failed |

## handoff

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 2/8 | 0 | 0 | 14 | 2 | 3,332 | 0 | 66 | 3,398 | 7.97 | 0.911 / 1.646 / 1.646 |
| wire | 6/8 | 0 | 0 | 16 | 6 | 3,414 | 0 | 56 | 3,470 | 8.55 | 1.016 / 1.394 / 1.394 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | -2.1% | -7.3% | -38.2 to +17.1% | 0 / 4 | 2 | 2 | +5.6% | -43.9% | failed |

## lookup

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 4/8 | 0 | 2 | 8 | 0 | 2,732 | 0 | 24 | 2,756 | 3.28 | 0.355 / 0.578 / 0.578 |
| wire | 4/8 | 0 | 2 | 8 | 0 | 2,620 | 0 | 16 | 2,636 | 4.84 | 0.414 / 1.186 / 1.186 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +4.4% | -47.3% | -186.8 to +18.5% | 0 / 0 | 0 | 4 | +4.1% | -16.7% | failed |

## repair

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 8/8 | 0 | 0 | 32 | 24 | 6,918 | 0 | 172 | 7,090 | 18.42 | 2.193 / 2.755 / 2.755 |
| wire | 0/8 | 0 | 0 | 20 | 12 | 3,388 | 0 | 102 | 3,490 | 14.59 | 1.780 / 2.783 / 2.783 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +50.8% | +20.8% | -2.9 to +50.3% | 8 / 0 | 0 | 0 | — | — | failed |

## route

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 6/8 | 0 | 2 | 8 | 6 | 1,048 | 0 | 24 | 1,072 | 3.87 | 0.446 / 0.677 / 0.677 |
| wire | 4/8 | 0 | 0 | 8 | 2 | 984 | 0 | 16 | 1,000 | 6.21 | 0.807 / 1.472 / 1.472 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +6.7% | -60.5% | -148.0 to +12.1% | 4 / 2 | 0 | 2 | +6.4% | -40.0% | failed |

## Regressions against terse verbs

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`repair-00/c0:candidate-first`, `repair-00/c0:baseline-first`, `repair-01/c0:baseline-first`, `repair-01/c0:candidate-first`, `repair-02/c0:baseline-first`, `repair-02/c0:candidate-first`, `repair-03/c0:baseline-first`, `repair-03/c0:candidate-first`, `route-00/c0:candidate-first`, `route-00/c0:baseline-first`, `route-01/c0:candidate-first`, `route-01/c0:baseline-first`

**Gained successes**

`handoff-00/c0:baseline-first`, `handoff-00/c0:candidate-first`, `handoff-03/c0:candidate-first`, `handoff-03/c0:baseline-first`, `route-02/c0:baseline-first`, `route-02/c0:candidate-first`

**Extra turns at equal or better outcomes**

`handoff-02/c0:baseline-first`, `handoff-02/c0:candidate-first`

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
