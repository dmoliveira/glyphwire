# Constrained generation with prefix reuse off

Profile `lookclient`. Model `qwen2.5-coder-1.5b-instruct-q4_k_m.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 288 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

Real Codex MCP reads, local Qwen decisions. All arms include the same explicit, exact **where** predicate. **brief** gets minified JSON, **wide** gets unrestricted rows, **wire** compacts only a unique hit. The clock includes transport, checking and local inference. A deterministic ID lookup alone does not require an LLM.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 42/96 | 0 | 24 | 96 | 96 | 72,048 | 0 | 192 | 72,240 | 79.82 | 0.685 / 1.662 / 2.156 |
| wide | 34/96 | 0 | 24 | 96 | 96 | 29,020 | 0 | 192 | 29,212 | 54.20 | 0.487 / 1.317 / 1.848 |
| wire | 34/96 | 0 | 24 | 96 | 96 | 39,508 | 0 | 192 | 39,700 | 57.78 | 0.516 / 1.209 / 2.433 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +45.0% | +27.6% | +17.1 to +37.5% | 20 / 12 | 0 | 22 | +69.3% | +51.4% | failed |
| wide | -35.9% | -6.6% | -27.9 to +10.6% | 0 / 0 | 0 | 34 | +0.0% | -2.9% | failed |

## builds

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 16/24 | 0 | 6 | 24 | 24 | 17,882 | 0 | 48 | 17,930 | 18.13 | 0.647 / 1.357 / 1.561 |
| wide | 10/24 | 0 | 6 | 24 | 24 | 5,036 | 0 | 48 | 5,084 | 13.56 | 0.444 / 1.443 / 1.786 |
| wire | 10/24 | 0 | 6 | 24 | 24 | 8,262 | 0 | 48 | 8,310 | 10.23 | 0.410 / 0.613 / 0.656 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +53.7% | +43.6% | +29.5 to +57.2% | 8 / 2 | 0 | 8 | +72.8% | +47.4% | failed |
| wide | -63.5% | +24.5% | -4.3 to +44.5% | 0 / 0 | 0 | 10 | +0.0% | +12.7% | failed |

## delivery

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 16/24 | 0 | 6 | 24 | 24 | 18,630 | 0 | 48 | 18,678 | 26.19 | 1.016 / 1.929 / 2.116 |
| wide | 12/24 | 0 | 6 | 24 | 24 | 5,084 | 0 | 48 | 5,132 | 10.04 | 0.377 / 0.725 / 1.008 |
| wire | 12/24 | 0 | 6 | 24 | 24 | 8,344 | 0 | 48 | 8,392 | 16.67 | 0.519 / 1.323 / 2.433 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +55.1% | +36.3% | +14.2 to +54.8% | 4 / 0 | 0 | 12 | +71.3% | +58.0% | failed |
| wide | -63.5% | -66.0% | -144.8 to -15.0% | 0 / 0 | 0 | 12 | +0.0% | -19.6% | failed |

## metrics

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 8/24 | 0 | 6 | 24 | 24 | 21,366 | 0 | 48 | 21,414 | 20.92 | 0.730 / 1.662 / 2.156 |
| wide | 6/24 | 0 | 6 | 24 | 24 | 13,010 | 0 | 48 | 13,058 | 15.23 | 0.584 / 1.052 / 1.232 |
| wire | 6/24 | 0 | 6 | 24 | 24 | 15,018 | 0 | 48 | 15,066 | 17.02 | 0.631 / 1.146 / 1.209 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +29.6% | +18.7% | +3.7 to +30.0% | 6 / 4 | 0 | 2 | +36.0% | -26.0% | failed |
| wide | -15.4% | -11.7% | -29.4 to +4.1% | 0 / 0 | 0 | 6 | +0.0% | -3.3% | failed |

## staff

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 2/24 | 0 | 6 | 24 | 24 | 14,170 | 0 | 48 | 14,218 | 14.58 | 0.567 / 1.008 / 1.444 |
| wide | 6/24 | 0 | 6 | 24 | 24 | 5,890 | 0 | 48 | 5,938 | 15.36 | 0.494 / 1.317 / 1.848 |
| wire | 6/24 | 0 | 6 | 24 | 24 | 7,884 | 0 | 48 | 7,932 | 13.85 | 0.470 / 1.205 / 1.258 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +44.2% | +5.0% | -24.9 to +21.3% | 2 / 6 | 0 | 0 | — | — | failed |
| wide | -33.6% | +9.8% | -12.4 to +33.6% | 0 / 0 | 0 | 6 | +0.0% | +1.3% | failed |

## Regressions against unfiltered results

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`builds-04/c0:candidate-first`, `builds-04/c0:baseline-first`, `builds-05/c0:candidate-first`, `builds-05/c0:baseline-first`, `builds-08/c0:baseline-first`, `builds-08/c0:candidate-first`, `builds-10/c0:baseline-first`, `builds-10/c0:candidate-first`, `delivery-02/c0:baseline-first`, `delivery-02/c0:candidate-first`, `delivery-06/c0:candidate-first`, `delivery-06/c0:baseline-first`, `metrics-02/c0:candidate-first`, `metrics-02/c0:baseline-first`, `metrics-04/c0:baseline-first`, `metrics-04/c0:candidate-first`, `metrics-06/c0:candidate-first`, `metrics-06/c0:baseline-first`, `staff-06/c0:baseline-first`, `staff-06/c0:candidate-first`

**Gained successes**

`builds-01/c0:baseline-first`, `builds-01/c0:candidate-first`, `metrics-05/c0:candidate-first`, `metrics-05/c0:baseline-first`, `metrics-08/c0:candidate-first`, `metrics-08/c0:baseline-first`, `staff-00/c0:candidate-first`, `staff-00/c0:baseline-first`, `staff-01/c0:candidate-first`, `staff-01/c0:baseline-first`, `staff-04/c0:candidate-first`, `staff-04/c0:baseline-first`

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
