# Shorter logs did not improve these repairs

[Explore the actual pairs](https://dmoliveira.github.io/glyphwire/native/) · [Frozen protocol](native-protocol.md) · [Observations](../results/native-cli/observations.jsonl) · [Full comparisons](../results/native-cli/summary.json)

A local Qwen3 4B model used the real Claude Code CLI to inspect a test log and answer with a small Python fix. Both inputs contained the same recoverable information. The compact log used 32.4% fewer total tokens, but six previously correct answers were lost. There were no gains. **Keep the original workflow for this task.**

Each arm got 32 generated functions twice, with order reversed. Eight functions were already correct. The other 24 needed a single comparison operator changed. The client used an isolated home, a read-only tool, bare mode and a local llama.cpp server. This is a test of a client and local model combination. It gives no result for a hosted Claude model. No code proposed by a model was executed.

## All 320 attempts

| Tool log · reply | Correct / 64 | Exact deliveries | Unneeded proposals | Turns | Total tokens | Total seconds | p50 / p95 / p99 seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original · operator | 22 | 64 | 14 | 130 | 131,988 | 330.82 | 4.64 / 9.00 / 10.74 |
| TSV · operator | 15 | 64 | 14 | 130 | 112,155 | 288.37 | 4.22 / 7.33 / 8.42 |
| Reversible · operator | 16 | 64 | 15 | 134 | 89,191 | 299.59 | 4.26 / 8.78 / 16.60 |
| Reversible · two letters | 7 | 63 | 14 | 128 | 84,981 | 303.71 | 4.30 / 7.61 / 16.19 |
| Reversible · return line | 17 | 64 | 13 | 128 | 83,074 | 325.53 | 4.57 / 8.64 / 15.02 |

Exact delivery requires one correctly linked tool call and the expected result in each subsequent model request. `predicate-17` in the second sweep of the letter-code arm failed that check. The record cannot distinguish a late tokenizer, original-data fallback or a different transport failure. It remains in the denominator. An unneeded proposal is a recognized operator or line instead of `STOP` on a passing function, even if it repeats the current expression. The letter-code count includes such a reply from the failed delivery.

The timing starts with each new client process and includes tool startup, inference, local transport and exit. The inference server stays warm. The machine was shared and busy. At this sample size p99 is the slowest run. Responses differed between sweeps on 0, 2, 3, 2 and 6 functions respectively. Temperature zero did not guarantee repeatability.

## What the total hides

In the primary comparison, input processing fell from 151.95 to 67.78 seconds. Generation went from 46.33 to 47.08 seconds. The rest of the measured time rose from 132.53 to 184.74 seconds. This remainder combines all other work and scheduling delays. It cannot isolate a particular wrapper cost.

The overall elapsed reduction was 9.4%. Its paired 95% interval ran from a 0.2% slowdown to a 17.2% saving. The 16 pairs correct under both formats saved 25.5% of tokens and 9.9% of time, with a time interval from an 8.3% slowdown to a 24.1% saving. That subset excludes six lost answers. The 24-row split lost two correct answers and the 48-row split lost four.

| Format change | Lost | Gained | Extra-turn pairs¹ | Newly unneeded² | Tokens saved | Time saved · 95% interval |
|---|---:|---:|---:|---:|---:|---:|
| Original → reversible | 6 | 0 | 3 | 1 | 32.4% | 9.4% · −0.2 to 17.2% |
| TSV → reversible | 4 | 5 | 6 | 2 | 20.5% | −3.9% · −16.0 to 6.8% |
| Return line → operator | 11 | 10 | 5 | 3 | −7.4% | 8.0% · −2.0 to 16.7% |
| Return line → two letters | 14 | 4 | 0 | 1 | −2.3% | 6.7% · −3.4 to 15.5% |
| Operator → two letters | 15 | 6 | 0 | 1 | 4.7% | −1.4% · −12.1 to 7.9% |

¹ More turns at equal or better per-attempt correctness. The first comparison used four more turns overall. ² A new unneeded proposal in the second format. Negative savings indicate an increase. None of these five comparisons cleared the [predeclared rule](https://github.com/dmoliveira/glyphwire/blob/b4ed4066d465a38276f4e405f770e592d1473124/docs/native-protocol.md). The bootstrap groups both orders of each function over 4,000 resamples. A rejected reply is retained by digest only. Unknown model costs are not zero costs.

## A narrower option

If a trusted host already has a small candidate set and test pairs, [local edit selection](edit-selection.md) can try every candidate without involving a model. Its inputs, assumptions and cost are different. The interactive report includes an example where a superficially unique fix is wrong. For read-only work with a literal name, see the [navigation trial](navigation.md).

Replay this study offline with `python -m bench.native_report --check` from a checkout using Python 3.11 or later. The replay rebuilds task order, expected answers, tool and prompt fingerprints, accepted edits, timings and comparisons. It cannot recover unrecorded private client messages or remeasure wall time.
