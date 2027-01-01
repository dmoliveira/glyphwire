# Study 22 · All recorded outcomes

## From first prompt through live verification

Input includes cache reads. After read includes the repeated context. Time includes retries. Accuracy also requires independent checks. Exact means the final edit restored all original source bytes.

| Model | Arm | Pass | Exact | False accepts | Retries | Turns | Reads | Before read | After read | Cached | Output | Total tokens | Seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Both | full | 16/16 | 16 | 0 | 0 | 32 | 16 | 4,300 | 26,860 | 0 | 607 | 31,767 | 235.74 |
| Both | trim | 16/16 | 16 | 0 | 0 | 32 | 16 | 4,300 | 16,072 | 0 | 606 | 20,978 | 246.73 |
| Both | combined | 16/16 | 16 | 0 | 0 | 32 | 16 | 4,764 | 16,536 | 0 | 609 | 21,909 | 226.90 |
| gpt-6-luna | full | 8/8 | 8 | 0 | 0 | 16 | 8 | 2,150 | 13,430 | 0 | 333 | 15,913 | 110.05 |
| gpt-6-luna | trim | 8/8 | 8 | 0 | 0 | 16 | 8 | 2,150 | 8,036 | 0 | 332 | 10,518 | 120.75 |
| gpt-6-luna | combined | 8/8 | 8 | 0 | 0 | 16 | 8 | 2,382 | 8,268 | 0 | 335 | 10,985 | 110.25 |
| gpt-6.1-terra | full | 8/8 | 8 | 0 | 0 | 16 | 8 | 2,150 | 13,430 | 0 | 274 | 15,854 | 125.69 |
| gpt-6.1-terra | trim | 8/8 | 8 | 0 | 0 | 16 | 8 | 2,150 | 8,036 | 0 | 274 | 10,460 | 125.98 |
| gpt-6.1-terra | combined | 8/8 | 8 | 0 | 0 | 16 | 8 | 2,382 | 8,268 | 0 | 274 | 10,924 | 116.66 |

## Matched comparisons

Positive percentages favor the second arm. Brackets show the 95% project bootstrap interval. The last columns list job IDs in the second arm. Extra turns are flagged at equal or better accuracy.

| Pair | Tokens saved | Time saved | Smaller | Faster | Lost | Gained | Extra turns |
|---|---:|---:|---:|---:|---|---|---|
| full → trim | 34.0% [22.5, 40.7] | -4.7% [-18.4, 3.8] | 16/16 | 7/16 | — | — | — |
| full → combined | 31.0% [18.0, 37.9] | 3.7% [-9.1, 14.7] | 16/16 | 9/16 | — | — | — |
| trim → combined | -4.4% [-6.3, -2.7] | 8.0% [0.5, 14.2] | 0/16 | 10/16 | — | — | — |

## Time in seconds

The first two phases are totals. Percentiles describe total time per job. At this size p95 and p99 are both the maximum.

| Arm | Through reply | Live checker | p50 | p95 | p99 |
|---|---:|---:|---:|---:|---:|
| full | 115.75 | 119.99 | 13.32 | 32.56 | 32.56 |
| trim | 137.35 | 109.37 | 15.04 | 24.98 | 24.98 |
| combined | 113.47 | 113.44 | 13.28 | 25.92 | 25.92 |

## Follow-up with the source supplied directly

First attempts only, with response time from the Codex client. These later calls are separate from the main experiment. Each row covers the same 16 bug and model pairs. The inline path reuses reference outputs only for identical source bytes.

| Path | Pass | Exact | Turns | Tool calls | Input | Cached | Output | Tokens | Response seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| tool | 16/16 | 16 | 32 | 16 | 21,300 | 0 | 609 | 21,909 | 104.49 |
| inline | 16/16 | 15 | 16 | 0 | 14,520 | 0 | 398 | 14,918 | 77.63 |

## Primary jobs

| ID | Defect | Model | Format | Pass | Exact | Tokens | Turns | Seconds |
|---:|---|---|---|---|---|---:|---:|---:|
| 1 | sign | gpt-6-luna | full | True | True | 3191 | 2 | 14.95 |
| 2 | sign | gpt-6-luna | trim | True | True | 2040 | 2 | 12.42 |
| 3 | sign | gpt-6-luna | combined | True | True | 2079 | 2 | 11.82 |
| 4 | sign | gpt-6.1-terra | trim | True | True | 2026 | 2 | 16.65 |
| 5 | sign | gpt-6.1-terra | combined | True | True | 2065 | 2 | 19.45 |
| 6 | sign | gpt-6.1-terra | full | True | True | 3188 | 2 | 14.07 |
| 7 | bytes | gpt-6.1-terra | combined | True | True | 1200 | 2 | 14.04 |
| 8 | bytes | gpt-6.1-terra | full | True | True | 2015 | 2 | 19.76 |
| 9 | bytes | gpt-6.1-terra | trim | True | True | 1145 | 2 | 19.98 |
| 10 | bytes | gpt-6-luna | full | True | True | 2017 | 2 | 15.77 |
| 11 | bytes | gpt-6-luna | combined | True | True | 1202 | 2 | 8.55 |
| 12 | bytes | gpt-6-luna | trim | True | True | 1148 | 2 | 17.98 |
| 13 | offset | gpt-6-luna | trim | True | True | 1053 | 2 | 16.13 |
| 14 | offset | gpt-6-luna | full | True | True | 1610 | 2 | 9.71 |
| 15 | offset | gpt-6-luna | combined | True | True | 1102 | 2 | 12.30 |
| 16 | offset | gpt-6.1-terra | combined | True | True | 1099 | 2 | 8.84 |
| 17 | offset | gpt-6.1-terra | trim | True | True | 1051 | 2 | 8.49 |
| 18 | offset | gpt-6.1-terra | full | True | True | 1608 | 2 | 10.50 |
| 19 | padding | gpt-6.1-terra | full | True | True | 1087 | 2 | 12.80 |
| 20 | padding | gpt-6.1-terra | trim | True | True | 978 | 2 | 15.42 |
| 21 | padding | gpt-6.1-terra | combined | True | True | 1032 | 2 | 13.20 |
| 22 | padding | gpt-6-luna | trim | True | True | 981 | 2 | 17.99 |
| 23 | padding | gpt-6-luna | combined | True | True | 1035 | 2 | 15.42 |
| 24 | padding | gpt-6-luna | full | True | True | 1089 | 2 | 12.52 |
| 25 | minutes | gpt-6-luna | combined | True | True | 2093 | 2 | 14.90 |
| 26 | minutes | gpt-6-luna | full | True | True | 3218 | 2 | 15.47 |
| 27 | minutes | gpt-6-luna | trim | True | True | 2044 | 2 | 15.04 |
| 28 | minutes | gpt-6.1-terra | full | True | True | 3191 | 2 | 16.77 |
| 29 | minutes | gpt-6.1-terra | combined | True | True | 2074 | 2 | 13.80 |
| 30 | minutes | gpt-6.1-terra | trim | True | True | 2028 | 2 | 14.50 |
| 31 | groups | gpt-6.1-terra | trim | True | True | 1150 | 2 | 24.98 |
| 32 | groups | gpt-6.1-terra | full | True | True | 2018 | 2 | 32.56 |
| 33 | groups | gpt-6.1-terra | combined | True | True | 1216 | 2 | 25.92 |
| 34 | groups | gpt-6-luna | combined | True | True | 1230 | 2 | 20.46 |
| 35 | groups | gpt-6-luna | trim | True | True | 1165 | 2 | 18.84 |
| 36 | groups | gpt-6-luna | full | True | True | 2036 | 2 | 16.60 |
| 37 | endian | gpt-6-luna | full | True | True | 1646 | 2 | 13.32 |
| 38 | endian | gpt-6-luna | trim | True | True | 1089 | 2 | 11.63 |
| 39 | endian | gpt-6-luna | combined | True | True | 1182 | 2 | 13.28 |
| 40 | endian | gpt-6.1-terra | trim | True | True | 1086 | 2 | 11.78 |
| 41 | endian | gpt-6.1-terra | combined | True | True | 1178 | 2 | 10.40 |
| 42 | endian | gpt-6.1-terra | full | True | True | 1644 | 2 | 7.33 |
| 43 | encoding | gpt-6.1-terra | combined | True | True | 1060 | 2 | 11.00 |
| 44 | encoding | gpt-6.1-terra | full | True | True | 1103 | 2 | 11.90 |
| 45 | encoding | gpt-6.1-terra | trim | True | True | 996 | 2 | 14.18 |
| 46 | encoding | gpt-6-luna | full | True | True | 1106 | 2 | 11.72 |
| 47 | encoding | gpt-6-luna | combined | True | True | 1062 | 2 | 13.51 |
| 48 | encoding | gpt-6-luna | trim | True | True | 998 | 2 | 10.73 |

[Summary and sensitivity](summary.json) · [Inline analysis](inline.json) · [Live calls](live.jsonl) · [Independent grades](grades.jsonl) · [Inline calls](inline.jsonl) · [Inline grades](inline-grades.jsonl)
