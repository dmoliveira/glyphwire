# Study 21 · Costs and checks

One job covers one issue on one model with one starting format and at most one genuine second call. All input and output costs include rejected replies. A pass requires the final patch to clear the live and held-out checks. A miss is an accepted patch that fails an independent case.

| Model | Format | First pass | Retries | Recovered | Misses | Final pass | Input | Cached | Output | Total | Time, s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Both | Full lines | 41/48 | 3 | 1 | 4 | 42/48 | 20,679 | 0 | 2,635 | 23,314 | 537.55 |
| Both | Trimmed lines | 45/48 | 0 | 0 | 3 | 45/48 | 15,568 | 0 | 2,283 | 17,851 | 493.70 |
| Both | Exact text | 42/48 | 3 | 2 | 3 | 44/48 | 14,790 | 0 | 3,159 | 17,949 | 548.73 |
| gpt-6-luna | Full lines | 19/24 | 2 | 0 | 3 | 19/24 | 10,607 | 0 | 1,363 | 11,970 | 282.30 |
| gpt-6-luna | Trimmed lines | 22/24 | 0 | 0 | 2 | 22/24 | 7,784 | 0 | 1,152 | 8,936 | 245.34 |
| gpt-6-luna | Exact text | 20/24 | 2 | 1 | 2 | 21/24 | 7,690 | 0 | 1,639 | 9,329 | 272.08 |
| gpt-6.1-terra | Full lines | 22/24 | 1 | 1 | 1 | 23/24 | 10,072 | 0 | 1,272 | 11,344 | 255.26 |
| gpt-6.1-terra | Trimmed lines | 23/24 | 0 | 0 | 1 | 23/24 | 7,784 | 0 | 1,131 | 8,915 | 248.35 |
| gpt-6.1-terra | Exact text | 22/24 | 1 | 1 | 1 | 23/24 | 7,100 | 0 | 1,520 | 8,620 | 276.65 |

## Matched comparisons

Positive savings favor the second format. Losses, gains and extra turns list job IDs for the second format. Extra turns are flagged when the second format needed another call to achieve equal or better accuracy.

| First → second | Initial token savings | Final token savings | Input | Output | Faster pairs | Lost | Gained | Extra turns |
|---|---:|---:|---:|---:|---:|---|---|---|
| Full lines → Trimmed lines | 18.5% | 23.4% | 24.7% | 13.4% | 28/48 | — | 12, 121, 143 | — |
| Full lines → Exact text | 25.3% | 23.0% | 28.5% | -19.9% | 24/48 | 87 | 11, 123, 142 | 129, 131 |
| Trimmed lines → Exact text | 8.3% | -0.5% | 5.0% | -38.4% | 15/48 | 87 | — | 129, 131 |

## Sensitivity

The 95% percentile intervals resample whole issues with both models together, with 100,000 draws and seed 2100. Shared successes include pairs that passed both ways. The project range drops each project in turn.

| Comparison | Token interval | Savings without one project | Time savings | Time interval | Shared successes | Time savings on shared successes | Interval |
|---|---|---|---:|---|---:|---:|---|
| Full lines → Trimmed lines | 13.8% to 32.5% | 17.9% to 25.2% | 8.2% | -2.3% to 17.0% | 42 | 10.0% | -0.9% to 19.5% |
| Full lines → Exact text | 8.1% to 35.2% | 16.9% to 26.4% | -2.1% | -13.2% to 7.8% | 41 | 4.6% | -6.1% to 14.3% |
| Trimmed lines → Exact text | -13.9% to 9.2% | -2.4% to 3.5% | -11.1% | -23.2% to 0.0% | 44 | -8.6% | -20.8% to 2.6% |

## Time including retries

All measurements are in seconds. The generation clock includes prompt construction and thread setup. The host clock covers parsing and fresh guest execution. The p99 of 48 jobs is their maximum.

| Format | Phase | Sum | p50 | p95 | p99 |
|---|---|---:|---:|---:|---:|
| Full lines | generation | 287.26 | 5.28 | 9.98 | 17.23 |
| Full lines | gate | 250.30 | 4.50 | 11.94 | 16.27 |
| Full lines | elapsed | 537.55 | 10.34 | 20.94 | 25.78 |
| Trimmed lines | generation | 252.67 | 4.84 | 9.26 | 9.43 |
| Trimmed lines | gate | 241.03 | 4.52 | 9.38 | 11.26 |
| Trimmed lines | elapsed | 493.70 | 9.78 | 16.21 | 18.64 |
| Exact text | generation | 289.90 | 5.46 | 10.55 | 17.06 |
| Exact text | gate | 258.84 | 5.22 | 9.48 | 10.90 |
| Exact text | elapsed | 548.73 | 10.41 | 17.78 | 26.68 |

## By issue

Each entry shows final passes out of two models and total tokens. The last two columns report independent case counts and how many of those cases distinguished the parent from the maintainer version.

| Issue | Full lines | Trimmed lines | Exact text | Reserved | Changed |
|---|---:|---:|---:|---:|---:|
| plural | 2/2 · 864 | 2/2 · 509 | 2/2 · 463 | 10 | 4 |
| tag | 1/2 · 1,151 | 2/2 · 1,111 | 2/2 · 1,056 | 20 | 9 |
| hour | 1/2 · 1,823 | 1/2 · 1,541 | 1/2 · 1,376 | 13 | 6 |
| integer | 2/2 · 858 | 2/2 · 622 | 2/2 · 529 | 11 | 4 |
| argument | 0/2 · 695 | 0/2 · 671 | 0/2 · 603 | 15 | 4 |
| digits | 2/2 · 753 | 2/2 · 579 | 2/2 · 580 | 11 | 5 |
| stamp | 2/2 · 540 | 2/2 · 563 | 2/2 · 487 | 12 | 8 |
| variant | 2/2 · 2,078 | 2/2 · 1,067 | 2/2 · 891 | 11 | 7 |
| boolean | 2/2 · 841 | 2/2 · 738 | 2/2 · 645 | 17 | 4 |
| url | 2/2 · 1,084 | 2/2 · 1,020 | 2/2 · 892 | 13 | 5 |
| year | 2/2 · 809 | 2/2 · 735 | 2/2 · 683 | 16 | 12 |
| length | 2/2 · 469 | 2/2 · 435 | 2/2 · 419 | 10 | 3 |
| summary | 2/2 · 820 | 2/2 · 735 | 2/2 · 630 | 10 | 6 |
| duration | 2/2 · 990 | 2/2 · 963 | 2/2 · 853 | 13 | 10 |
| column | 2/2 · 1,017 | 2/2 · 917 | 1/2 · 1,536 | 14 | 8 |
| level | 2/2 · 824 | 2/2 · 531 | 2/2 · 495 | 9 | 2 |
| entity | 2/2 · 561 | 2/2 · 545 | 2/2 · 518 | 10 | 5 |
| grouping | 2/2 · 1,231 | 2/2 · 732 | 2/2 · 698 | 12 | 8 |
| timestamp | 2/2 · 435 | 2/2 · 435 | 2/2 · 397 | 11 | 1 |
| config | 2/2 · 1,022 | 2/2 · 899 | 2/2 · 994 | 12 | 4 |
| fraction | 1/2 · 1,488 | 2/2 · 565 | 2/2 · 641 | 30 | 10 |
| name | 2/2 · 820 | 2/2 · 678 | 2/2 · 1,447 | 8 | 1 |
| option | 2/2 · 588 | 2/2 · 589 | 2/2 · 527 | 14 | 9 |
| logging | 1/2 · 1,553 | 2/2 · 671 | 2/2 · 589 | 10 | 7 |

## Which checks caught a problem?

The table scores every real primary attempt independently, including the first answer when a retry was needed. No new retry is inferred. Later rows can only reject more candidates.

| Checks applied | Accepted | Accepted but failed held-out checks |
|---|---:|---:|
| Example only | 143 | 10 |
| Example + two ordinary | 143 | 10 |
| All seven live checks | 141 | 10 |

## Triggered diagnostic retries

The new no-feedback control ran later on the same first failed jobs, up to one per issue and model and twelve total. The table covers second calls only. New controls do not enter the primary ledger.

| Message | Requests | Tokens | Passes |
|---|---:|---:|---:|
| Failed edit and diagnostic | 6 | 2,989 | 3 |
| No feedback | 6 | 2,528 | 3 |

## Separate check-selection experiment

We tested 157 variants of the parent and 316 variants of the maintainer version. Of the latter, 139 passed the supplied example and failed at least one independent case before collapsing identical outcomes within each issue. The selector chose a different pair on 8 issues.

A higher count means more faulty proposals detected. The mean for a random pair is calculated over all 15 pairs. Model results include only first replies that passed the supplied example and failed an independent case. These can include several similar proposals on one bug.

| Proposals | Eligible | Ordinary two | Selected two | Random two, mean | All six |
|---|---:|---:|---:|---:|---:|
| Synthetic, distinct outcomes | 104 | 39 | 47 | 44.6 | 73 |
| Real first attempts | 10 | 0 | 0 | 0.0 | 0 |

[Protocol](PROTOCOL.md) · [Selection protocol](SELECTION.md) · [Check choices by issue](selection.json) · [Source and test links](NOTICES.md) · [Raw measurements and comparisons](summary.json) · [Reproduce](REPRODUCE.md)

## Where visible prompt tokens went

This attribution uses a separate count of initial messages, one per issue. Each tokenizer encodes the system, developer and user text separately. We leave out the service wrapper, output and retries. These counts cannot replace the provider measurements above.

| Encoding | Full | Trimmed | Exact | Removed lines with numbers | Remaining line numbers | Shorter instructions |
|---|---:|---:|---:|---:|---:|---:|
| cl100k_base | 8,777 | 6,839 | 5,776 | 1,938 | 679 | 384 |
| o200k_base | 8,810 | 6,872 | 5,809 | 1,938 | 679 | 384 |

The order matters. The first step charges the numbers and separators of omitted lines to trimming. Removing only the remaining line prefixes is the second step. The last column isolates the difference in edit instructions. [Prompt data per issue](tokenizers.json)

## Local preview time

The in-process preview API replayed 48 exact-text replies three times. Its structural decision matched the live parser for all 144 observations, including rejections. It reconstructed the same diff where valid. This is a later replay of extracted functions with minimal class wrappers. No model inference, CLI startup, file I/O or guest execution is included. Times are in milliseconds and include interruptions on a busy host.

| Operation | p50 | p95 | p99 |
|---|---:|---:|---:|
| Build request | 1.042 | 38.889 | 125.265 |
| Validate reply and show diff | 4.050 | 91.301 | 201.277 |
| Both operations | 5.781 | 117.716 | 245.113 |

[Recorded preview times](latency.json) · [Read-only preview example](REPRODUCE.md)

## Two additional sensitivity checks

We added these after initial observations. They do not change the original outcomes or the number of calls.

- Ignoring only the class of a raised exception on the actual final attempts would change the grade for the following job IDs — 87.
- Choosing a uniformly random pair independently on each issue would reach at least the selected synthetic score in 33.4% of possible assignments. We compute the exact distribution of the sum over the 15 possible pairs for each issue. This concerns check choice on fixed data, not the probability of success on future bugs.
