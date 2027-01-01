# Study 20 · Measured costs and outcomes

These tables price every main-trial request and its local check. Each job means one bug, model, order and policy. Percentage savings compare short-first with full-first. A negative figure means the shorter view cost more. The final grade requires the last attempt to pass every host and held-out check.

## Where the tokens went

| Cost | Full first | Short first | Difference in favor of short first |
|---|---:|---:|---:|
| Initial input | 37,464 | 25,388 | 12,076 |
| Initial output | 2,895 | 3,730 | -835 |
| Retry input | 2,142 | 2,789 | -647 |
| Retry output | 278 | 260 | 18 |
| Total tokens | 42,779 | 32,167 | 10,612 |
| Cached input | 0 | 0 | 0 |
| Uncached input | 39,606 | 28,177 | 11,429 |
| Requests | 51 | 52 | -1 |
| Generation, s | 221.74 | 236.07 | -14.32 |
| Host checks, s | 434.43 | 434.64 | -0.21 |
| Total time, s | 656.18 | 670.70 | -14.53 |

## Attempts and recoveries

| Policy | Passed on first try | Retries | Recovered | Both failed live | Accepted then failed hidden | Final passes |
|---|---:|---:|---:|---:|---:|---:|
| Full first | 45/48 | 3 | 1 | 2 | 0 | 46/48 |
| Short first | 43/48 | 4 | 1 | 3 | 1 | 44/48 |

The next comparison keeps the first attempt of each measured job as a diagnostic. The rows reuse responses. Each loss is a previously passing repair that failed with the shorter view. Each extra turn counts a matched pair that needed more requests for equal or better accuracy.

| Comparison | Full passed | Short passed | Token savings | Time savings | Losses | Gains | Extra turns |
|---|---:|---:|---:|---:|---:|---:|---:|
| First attempt only | 45/48 | 43/48 | 27.9% | -4.4% | 3 | 1 | 0 |
| Short first with retry vs full once | 45/48 | 44/48 | 20.3% | -11.4% | 2 | 1 | 3 |
| Both allow one retry | 46/48 | 44/48 | 24.8% | -2.2% | 2 | 0 | 1 |
| Passed both ways | 44/44 | 44/44 | 27.8% | -1.2% | 0 | 0 | 1 |

## By model and block

| Run | Full passed | Short passed | Full tokens | Short tokens | Token savings | Uncached input savings | Time savings |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1/gpt-6-luna | 11/12 | 10/12 | 10,975 | 9,344 | 14.9% | 17.6% | 6.6% |
| 1/gpt-6.1-terra | 12/12 | 12/12 | 10,776 | 7,287 | 32.4% | 37.0% | -1.8% |
| 2/gpt-6-luna | 11/12 | 10/12 | 10,960 | 8,064 | 26.4% | 28.8% | -7.1% |
| 2/gpt-6.1-terra | 12/12 | 12/12 | 10,068 | 7,472 | 25.8% | 32.2% | -2.4% |
| gpt-6-luna | 22/24 | 20/24 | 21,935 | 17,408 | 20.6% | 23.2% | -2.3% |
| gpt-6.1-terra | 24/24 | 24/24 | 20,844 | 14,759 | 29.2% | 34.7% | -2.2% |
| Block 1 | 23/24 | 22/24 | 21,751 | 16,631 | 23.5% | 27.3% | 2.7% |
| Block 2 | 23/24 | 22/24 | 21,028 | 15,536 | 26.1% | 30.4% | -4.8% |
| Overall | 46/48 | 44/48 | 42,779 | 32,167 | 24.8% | 28.9% | -2.2% |

## Timing distribution

| Clock, s | Policy | p50 | p95 | p99 |
|---|---|---:|---:|---:|
| Generation | Full first | 4.14 | 9.72 | 10.01 |
| Generation | Short first | 4.41 | 9.53 | 11.03 |
| Host check | Full first | 6.58 | 23.61 | 27.10 |
| Host check | Short first | 6.80 | 28.17 | 43.08 |
| Total | Full first | 10.44 | 32.05 | 36.83 |
| Total | Short first | 11.83 | 34.83 | 54.10 |

Times are measured per job, including any second call. Percentiles use nearest ranks. At 48 jobs per policy, p99 is the observed maximum. The total excludes setup, log writes between attempts and separate grading. It includes fresh thread and local interpreter startup.

## Workload sensitivity

| Subset | Pairs | Fewer tokens | Faster | Token savings | Time savings |
|---|---:|---:|---:|---:|---:|
| All | 48 | 38 | 22 | 24.8% | -2.2% |
| Both pass | 44 | 36 | 21 | 27.8% | -1.2% |
| Changed prompt | 40 | 36 | 18 | 27.7% | -1.8% |
| Identical input | 8 | 2 | 4 | -16.6% | -5.1% |

95% percentile intervals for savings use 100,000 paired bootstrap draws, seed 2020. Resample issues, preserving all model and block observations of a sampled issue. The same-success subset includes only pairs where both final repairs passed.

| Subset | Total tokens | Generation time | Time including checks |
|---|---:|---:|---:|
| All | 16.3% to 33.5% | -17.2% to 4.4% | -17.5% to 11.8% |
| Both pass | 21.4% to 34.9% | -15.3% to 6.7% | -17.5% to 15.0% |

| Project excluded | Token savings | Generation savings | Total time savings |
|---|---:|---:|---:|
| Suor/funcy | 26.8% | -4.3% | -1.5% |
| WoLpH/python-utils | 24.7% | -5.7% | -1.6% |
| dgilland/pydash | 18.2% | -8.3% | 3.6% |
| jmespath/jmespath.py | 25.5% | -7.3% | -2.5% |
| jquast/wcwidth | 25.9% | -7.0% | -3.1% |
| python-semver/python-semver | 25.0% | -7.0% | -6.0% |

## Per issue

| Function | Full passed | Short passed | Full retries | Short retries | Token savings | Time savings |
|---|---:|---:|---:|---:|---:|---:|
| intersection | 4/4 | 4/4 | 0 | 0 | 42.7% | 4.8% |
| Version.__getitem__ | 4/4 | 4/4 | 0 | 0 | 14.7% | -22.3% |
| _cut_iter | 4/4 | 3/4 | 0 | 1 | -28.4% | -12.0% |
| replace | 4/4 | 3/4 | 0 | 0 | 43.2% | -13.4% |
| camel_to_underscore | 4/4 | 4/4 | 0 | 1 | 26.2% | -15.5% |
| Version.bump_build | 4/4 | 4/4 | 0 | 0 | 31.5% | 43.3% |
| rounder | 2/4 | 2/4 | 3 | 2 | 11.2% | 9.6% |
| Functions._func_to_number | 4/4 | 4/4 | 0 | 0 | -0.8% | 2.8% |
| _clip_simple | 4/4 | 4/4 | 0 | 0 | 20.2% | 8.9% |
| truncate | 4/4 | 4/4 | 0 | 0 | 35.9% | 1.7% |
| Version.next_version | 4/4 | 4/4 | 0 | 0 | 26.4% | -14.5% |
| delimitedpathjoin | 4/4 | 4/4 | 0 | 0 | 47.6% | -43.4% |

## Every failed first attempt

| Job | Issue | Model | First view | Trigger | Passed after retry |
|---|---|---|---|---|---|
| 9 | stride | gpt-6-luna | short | example | no |
| 18 | sigma | gpt-6-luna | short | address | yes |
| 25 | rounding | gpt-6-luna | short | example | no |
| 26 | rounding | gpt-6-luna | full | example | no |
| 27 | rounding | gpt-6.1-terra | full | example | yes |
| 71 | rounding | gpt-6-luna | full | example | no |
| 72 | rounding | gpt-6-luna | short | example | no |

## Follow-up on earlier failures

The two feedback formats ran later. The first row repeats the matching original retry only. The table excludes the common initial attempt. We charge the format instructions and the previous patch within each message.

| Message | Requests | Input | Output | Tokens | Passed |
|---|---:|---:|---:|---:|---:|
| Original retry | 4 | 2,672 | 356 | 3,028 | 2/4 |
| English | 4 | 3,025 | 479 | 3,504 | 4/4 |
| Compact rows | 4 | 3,005 | 353 | 3,358 | 3/4 |

See the [full analysis](summary.json), [follow-up audit](audit.json), [protocol](PROTOCOL.md) and [case sources](CASES.md).
