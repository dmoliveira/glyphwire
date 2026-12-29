# Constrained generation with prefix reuse off

Profile `symbols`. Model `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 288 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

Each read runs git grep on the same source revision through the Codex MCP client. **brief** returns minified JSON, **wire** wraps the JSON tool, **text** uses short lines. Each format retains IDs, paths, lines, symbol types and names. The timer includes Git, MCP and the local model decision. The benchmark initiates the reads. No hosted agent or editor acted on a result.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 92/96 | 0 | 0 | 96 | 96 | 55,296 | 0 | 192 | 55,488 | 160.08 | 1.576 / 2.716 / 3.033 |
| text | 90/96 | 0 | 2 | 96 | 96 | 30,528 | 0 | 192 | 30,720 | 120.80 | 1.158 / 2.166 / 3.014 |
| wire | 92/96 | 0 | 2 | 96 | 96 | 37,920 | 0 | 192 | 38,112 | 121.75 | 1.113 / 2.377 / 3.157 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +31.3% | +23.9% | +15.7 to +30.7% | 4 / 4 | 0 | 88 | +31.4% | +23.4% | failed |
| text | -24.1% | -0.8% | -10.8 to +7.7% | 2 / 4 | 0 | 88 | -24.2% | -0.7% | failed |

## adapters

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 22/24 | 0 | 0 | 24 | 24 | 14,184 | 0 | 48 | 14,232 | 42.84 | 1.754 / 2.812 / 2.955 |
| text | 22/24 | 0 | 0 | 24 | 24 | 7,872 | 0 | 48 | 7,920 | 29.78 | 1.153 / 1.701 / 2.713 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 9,720 | 0 | 48 | 9,768 | 29.73 | 1.026 / 2.101 / 2.819 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +31.4% | +30.6% | +17.3 to +42.3% | 0 / 2 | 0 | 22 | +31.4% | +30.9% | positive |
| text | -23.3% | +0.2% | -16.8 to +15.0% | 0 / 2 | 0 | 22 | -23.3% | +2.5% | failed |

## analysis

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 13,332 | 0 | 48 | 13,380 | 36.03 | 1.499 / 2.402 / 2.448 |
| text | 24/24 | 0 | 0 | 24 | 24 | 6,924 | 0 | 48 | 6,972 | 32.48 | 1.187 / 2.303 / 3.014 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 8,868 | 0 | 48 | 8,916 | 32.56 | 1.137 / 2.870 / 3.157 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +33.4% | +9.6% | -14.9 to +28.0% | 0 / 0 | 0 | 24 | +33.4% | +9.6% | inconclusive |
| text | -27.9% | -0.2% | -33.7 to +22.9% | 0 / 0 | 0 | 24 | -27.9% | -0.2% | failed |

## encoding

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 22/24 | 0 | 0 | 24 | 24 | 14,272 | 0 | 48 | 14,320 | 37.61 | 1.432 / 2.367 / 3.033 |
| text | 22/24 | 0 | 0 | 24 | 24 | 7,936 | 0 | 48 | 7,984 | 29.46 | 1.073 / 2.091 / 2.166 |
| wire | 24/24 | 0 | 0 | 24 | 24 | 9,808 | 0 | 48 | 9,856 | 30.40 | 1.230 / 1.941 / 2.075 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +31.2% | +19.2% | +4.1 to +30.1% | 0 / 2 | 0 | 22 | +31.2% | +18.2% | positive |
| text | -23.4% | -3.2% | -12.8 to +5.4% | 0 / 2 | 0 | 22 | -23.5% | -4.9% | failed |

## formats

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 24/24 | 0 | 0 | 24 | 24 | 13,508 | 0 | 48 | 13,556 | 43.59 | 1.821 / 2.716 / 2.725 |
| text | 22/24 | 0 | 2 | 24 | 24 | 7,796 | 0 | 48 | 7,844 | 29.07 | 1.138 / 1.903 / 2.141 |
| wire | 20/24 | 0 | 2 | 24 | 24 | 9,524 | 0 | 48 | 9,572 | 29.05 | 1.058 / 2.106 / 2.463 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +29.4% | +33.4% | +23.8 to +41.9% | 4 / 0 | 0 | 20 | +29.4% | +33.9% | failed |
| text | -22.0% | +0.1% | -10.3 to +11.6% | 2 / 0 | 0 | 20 | -22.0% | -0.1% | failed |

## Regressions against unfiltered results

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`formats-07/c0:candidate-first`, `formats-07/c0:baseline-first`, `formats-10/c0:baseline-first`, `formats-10/c0:candidate-first`

**Gained successes**

`adapters-06/c0:candidate-first`, `adapters-06/c0:baseline-first`, `encoding-08/c0:baseline-first`, `encoding-08/c0:candidate-first`

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

`formats-10/c0:baseline-first`, `formats-10/c0:candidate-first`

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
