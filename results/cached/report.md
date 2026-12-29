# Constrained generation with prefix reuse on for follow-ups

Profile `combined`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 64 task attempts from 8 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The candidate is **wire**. **brief** uses terse verbs, **english** uses fixed sentences, and **json** uses minified action objects. Each arm sees commands beside each choice and uses the same adaptive record optimizer. The wire arm uses local lowercase aliases, STOP and OK, plus typed patches.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 6/16 | 0 | 0 | 34 | 18 | 7,260 | 4,028 | 226 | 7,486 | 25.77 | 0.687 / 4.585 / 4.585 |
| json | 14/16 | 0 | 0 | 58 | 42 | 17,190 | 11,236 | 728 | 17,918 | 56.28 | 3.567 / 6.088 / 6.088 |
| brief | 8/16 | 0 | 0 | 40 | 24 | 8,174 | 4,826 | 194 | 8,368 | 27.56 | 1.439 / 3.272 / 3.272 |
| wire | 10/16 | 0 | 0 | 46 | 30 | 9,442 | 5,812 | 192 | 9,634 | 16.64 | 1.000 / 2.266 / 2.266 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | -28.7% | +35.4% | -25.7 to +57.9% | 0 / 4 | 4 | 6 | +13.7% | +55.2% | failed |
| json | +46.2% | +70.4% | +60.5 to +82.4% | 4 / 0 | 0 | 10 | +28.3% | +61.8% | failed |
| brief | -15.1% | +39.6% | +5.5 to +63.0% | 0 / 2 | 2 | 8 | +3.9% | +41.6% | failed |

## repair

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 6/16 | 0 | 0 | 34 | 18 | 7,260 | 4,028 | 226 | 7,486 | 25.77 | 0.687 / 4.585 / 4.585 |
| json | 14/16 | 0 | 0 | 58 | 42 | 17,190 | 11,236 | 728 | 17,918 | 56.28 | 3.567 / 6.088 / 6.088 |
| brief | 8/16 | 0 | 0 | 40 | 24 | 8,174 | 4,826 | 194 | 8,368 | 27.56 | 1.439 / 3.272 / 3.272 |
| wire | 10/16 | 0 | 0 | 46 | 30 | 9,442 | 5,812 | 192 | 9,634 | 16.64 | 1.000 / 2.266 / 2.266 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | -28.7% | +35.4% | -25.7 to +57.9% | 0 / 4 | 4 | 6 | +13.7% | +55.2% | failed |
| json | +46.2% | +70.4% | +60.5 to +82.4% | 4 / 0 | 0 | 10 | +28.3% | +61.8% | failed |
| brief | -15.1% | +39.6% | +5.5 to +63.0% | 0 / 2 | 2 | 8 | +3.9% | +41.6% | failed |

## Regressions against terse verbs

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

None

**Gained successes**

`repair-12/c0:baseline-first`, `repair-12/c0:candidate-first`

**Extra turns at equal or better outcomes**

`repair-12/c0:baseline-first`, `repair-12/c0:candidate-first`

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
