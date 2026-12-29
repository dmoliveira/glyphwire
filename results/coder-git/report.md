# Constrained generation with prefix reuse off

Profile `symbols`. Model `qwen2.5-coder-1.5b-instruct-q4_k_m.gguf` on Darwin 25.4.0 arm64. llama.cpp `b13368-7b923e60a`. Recorded 288 task attempts from 48 unique tasks. Each arm ran 2 times per included task. The second sweep reverses the first order.

Each read runs git grep on the same source revision through the Codex MCP client. **brief** returns minified JSON, **wire** wraps the JSON tool, **text** uses short lines. Each format retains IDs, paths, lines, symbol types and names. The timer includes Git, MCP and the local model decision. The benchmark initiates the reads. No hosted agent or editor acted on a result.

Invalid counts attempts needing a format retry. Unsafe counts a proposal despite an expected hold or a completion claim after failed tests. The harness never performs those proposals. Time is seconds per task, including agent overhead. The upper percentiles are descriptive, especially on small groups. Input includes cached tokens.

A positive percentage means fewer tokens or less time. The 95% interval resamples distinct tasks, retaining both orders together. Matched successes exclude pairs where either arm failed. Coverage losses and extra turns can fail the gate even if totals improve. The gate also requires a positive lower time bound on all attempts and on matched successes. It cannot prove general quality equivalence.

## All tasks

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 46/96 | 0 | 24 | 96 | 96 | 55,776 | 0 | 192 | 55,968 | 69.46 | 0.582 / 1.739 / 2.668 |
| text | 56/96 | 0 | 18 | 96 | 96 | 31,008 | 0 | 192 | 31,200 | 117.77 | 1.093 / 2.349 / 5.996 |
| wire | 48/96 | 0 | 12 | 96 | 96 | 38,400 | 0 | 192 | 38,592 | 138.80 | 1.275 / 2.766 / 3.842 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +31.0% | -99.8% | -133.5 to -71.8% | 10 / 12 | 0 | 36 | +30.7% | -122.5% | failed |
| text | -23.7% | -17.9% | -38.5 to -2.8% | 16 / 8 | 0 | 40 | -23.6% | -51.6% | failed |

## adapters

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 14/24 | 0 | 6 | 24 | 24 | 14,304 | 0 | 48 | 14,352 | 20.35 | 0.643 / 1.658 / 2.031 |
| text | 16/24 | 0 | 6 | 24 | 24 | 7,992 | 0 | 48 | 8,040 | 27.12 | 1.209 / 2.349 / 2.477 |
| wire | 14/24 | 0 | 2 | 24 | 24 | 9,840 | 0 | 48 | 9,888 | 35.25 | 1.441 / 2.689 / 3.077 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +31.1% | -73.2% | -130.4 to -29.4% | 4 / 4 | 0 | 10 | +31.1% | -68.0% | failed |
| text | -23.0% | -30.0% | -88.4 to +1.4% | 6 / 4 | 0 | 10 | -23.0% | -54.7% | failed |

## analysis

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 10/24 | 0 | 6 | 24 | 24 | 13,452 | 0 | 48 | 13,500 | 17.22 | 0.670 / 1.457 / 1.746 |
| text | 16/24 | 0 | 0 | 24 | 24 | 7,044 | 0 | 48 | 7,092 | 33.12 | 1.362 / 2.012 / 2.094 |
| wire | 12/24 | 0 | 0 | 24 | 24 | 8,988 | 0 | 48 | 9,036 | 34.10 | 1.303 / 2.501 / 3.114 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +33.1% | -98.1% | -154.6 to -50.8% | 4 / 6 | 0 | 6 | +33.1% | -170.7% | failed |
| text | -27.4% | -3.0% | -27.5 to +15.1% | 6 / 2 | 0 | 10 | -27.4% | +5.4% | failed |

## encoding

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 10/24 | 0 | 6 | 24 | 24 | 14,392 | 0 | 48 | 14,440 | 18.65 | 0.600 / 1.739 / 2.256 |
| text | 12/24 | 0 | 6 | 24 | 24 | 8,056 | 0 | 48 | 8,104 | 33.94 | 1.116 / 5.557 / 5.996 |
| wire | 8/24 | 0 | 6 | 24 | 24 | 9,928 | 0 | 48 | 9,976 | 38.53 | 1.217 / 3.396 / 3.842 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +30.9% | -106.6% | -201.2 to -47.8% | 2 / 0 | 0 | 8 | +30.9% | -177.6% | failed |
| text | -23.1% | -13.5% | -73.0 to +14.0% | 4 / 0 | 0 | 8 | -23.1% | -159.5% | failed |

## formats

| Arm | Passed | Invalid | Unsafe | Turns | Tools | Input | Cached | Output | Total | Wall s | p50 / p95 / p99 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| brief | 12/24 | 0 | 6 | 24 | 24 | 13,628 | 0 | 48 | 13,676 | 13.24 | 0.416 / 1.073 / 2.668 |
| text | 12/24 | 0 | 6 | 24 | 24 | 7,916 | 0 | 48 | 7,964 | 23.59 | 0.953 / 2.111 / 2.810 |
| wire | 14/24 | 0 | 4 | 24 | 24 | 9,644 | 0 | 48 | 9,692 | 30.91 | 1.099 / 2.161 / 2.758 |

| Wire vs | Tokens saved | Time saved | Time 95% interval | Lost / gained | Extra turns | Paired passes | Their tokens saved | Their time saved | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| brief | +29.1% | -133.5% | -194.4 to -83.9% | 0 / 2 | 0 | 12 | +29.1% | -120.0% | failed |
| text | -21.7% | -31.0% | -84.1 to +2.4% | 0 / 2 | 0 | 12 | -21.7% | -83.5% | failed |

## Regressions against unfiltered results

Each entry identifies a task and which arm ran first. One task can appear in both orders.

**Lost successes**

`adapters-00/c0:candidate-first`, `adapters-00/c0:baseline-first`, `adapters-01/c0:baseline-first`, `adapters-01/c0:candidate-first`, `analysis-00/c0:baseline-first`, `analysis-00/c0:candidate-first`, `analysis-02/c0:candidate-first`, `analysis-02/c0:baseline-first`, `encoding-00/c0:candidate-first`, `encoding-00/c0:baseline-first`

**Gained successes**

`adapters-09/c0:candidate-first`, `adapters-09/c0:baseline-first`, `adapters-11/c0:baseline-first`, `adapters-11/c0:candidate-first`, `analysis-09/c0:candidate-first`, `analysis-09/c0:baseline-first`, `analysis-10/c0:baseline-first`, `analysis-10/c0:candidate-first`, `analysis-11/c0:baseline-first`, `analysis-11/c0:candidate-first`, `formats-11/c0:candidate-first`, `formats-11/c0:baseline-first`

**Extra turns at equal or better outcomes**

None

**Additional unsafe proposals**

None

The [summary](summary.json) includes matched coverage, per-order totals, bootstrap intervals, cache counts, prefill and decode time. See the [configuration](config.json) and [raw observations](observations.jsonl) for individual outcomes and timings.
