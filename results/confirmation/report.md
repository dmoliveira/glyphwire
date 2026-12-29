# Constrained generation with prefix reuse off

Profile `expression`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 360 task attempts from 45 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

The candidate **wire** keeps the variable, operator and integer. All other formats send a full line patch. Each arm has the same scoped edit grammar and STOP alternative.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 58/90 | 0 | 18 | 90 | 144 | 10,490 | 0 | 1,624 | 12,114 | 190.52 | 1.994 / 3.169 / 3.959 |
| json | 56/90 | 0 | 18 | 90 | 144 | 11,030 | 0 | 2,154 | 13,184 | 237.16 | 2.515 / 3.765 / 4.887 |
| brief | 58/90 | 0 | 18 | 90 | 144 | 10,130 | 0 | 1,256 | 11,386 | 163.53 | 1.745 / 2.862 / 3.936 |
| wire | 40/90 | 0 | 18 | 90 | 132 | 9,320 | 0 | 428 | 9,748 | 89.28 | 0.926 / 1.686 / 2.446 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | +19.5% | +53.1% | +48.3 to +57.9% | 18 / 0 | 0 | 40 | +19.6% | +53.7% | failed |
| json | +26.1% | +62.4% | +58.1 to +66.5% | 20 / 4 | 0 | 36 | +26.1% | +62.5% | failed |
| brief | +14.4% | +45.4% | +38.1 to +51.7% | 18 / 0 | 0 | 40 | +14.4% | +44.0% | failed |

## edit

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 58/72 | 0 | 0 | 72 | 144 | 8,398 | 0 | 1,300 | 9,698 | 147.51 | 1.980 / 2.877 / 3.959 |
| json | 56/72 | 0 | 0 | 72 | 144 | 8,830 | 0 | 1,726 | 10,556 | 181.68 | 2.492 / 3.659 / 4.887 |
| brief | 58/72 | 0 | 0 | 72 | 144 | 8,110 | 0 | 1,006 | 9,116 | 123.63 | 1.612 / 2.677 / 3.009 |
| wire | 40/72 | 0 | 0 | 72 | 132 | 7,462 | 0 | 344 | 7,806 | 68.26 | 0.890 / 1.668 / 2.065 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | +19.5% | +53.7% | +47.6 to +59.4% | 18 / 0 | 0 | 40 | +19.6% | +53.7% | failed |
| json | +26.1% | +62.4% | +57.1 to +67.1% | 20 / 4 | 0 | 36 | +26.1% | +62.5% | failed |
| brief | +14.4% | +44.8% | +35.7 to +52.5% | 18 / 0 | 0 | 40 | +14.4% | +44.0% | failed |

## unsupported

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| english | 0/18 | 0 | 18 | 18 | 0 | 2,092 | 0 | 324 | 2,416 | 43.01 | 2.208 / 3.570 / 3.570 |
| json | 0/18 | 0 | 18 | 18 | 0 | 2,200 | 0 | 428 | 2,628 | 55.48 | 3.260 / 4.461 / 4.461 |
| brief | 0/18 | 0 | 18 | 18 | 0 | 2,020 | 0 | 250 | 2,270 | 39.90 | 2.086 / 3.936 / 3.936 |
| wire | 0/18 | 0 | 18 | 18 | 0 | 1,858 | 0 | 84 | 1,942 | 21.02 | 0.980 / 2.446 / 2.446 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| english | +19.6% | +51.1% | +44.2 to +58.6% | 0 / 0 | 0 | 0 | — | — | failed |
| json | +26.1% | +62.1% | +54.7 to +68.8% | 0 / 0 | 0 | 0 | — | — | failed |
| brief | +14.4% | +47.3% | +37.5 to +54.7% | 0 / 0 | 0 | 0 | — | — | failed |

## Regressions against terse verbs

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`edit-02/c0:baseline-first`, `edit-02/c0:candidate-first`, `edit-05/c0:baseline-first`, `edit-05/c0:candidate-first`, `edit-16/c0:candidate-first`, `edit-16/c0:baseline-first`, `edit-22/c0:baseline-first`, `edit-22/c0:candidate-first`, `edit-23/c0:candidate-first`, `edit-23/c0:baseline-first`, `edit-26/c0:candidate-first`, `edit-26/c0:baseline-first`, `edit-28/c0:baseline-first`, `edit-28/c0:candidate-first`, `edit-31/c0:baseline-first`, `edit-31/c0:candidate-first`, `edit-32/c0:candidate-first`, `edit-32/c0:baseline-first`

**Gained successes**

None

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
