# Additional experiments · Scope and repetition

These experiments were designed after observing failures in the main run. The selected problems favor formats that directly address those failures. The data below never enter the primary cost, accuracy or speed totals.

## Which diagnostic helped on a second call?

The first two rows reuse the [original study](PROTOCOL.md). English and fields are new calls on precisely the same failed starts. Both show the allowed body range, preserve the signature and docstring, and specify the first failure. The behavioral diagnostic requires an exact exception class. The scope diagnostic identifies prohibited lines. All rows charge only the second attempt.

| Retry message | Calls | Input | Output | Total tokens | Passed |
|---|---:|---:|---:|---:|---:|
| No feedback | 6 | 2,150 | 378 | 2,528 | 3/6 |
| Original diagnostic | 6 | 2,583 | 406 | 2,989 | 3/6 |
| Explicit English | 6 | 2,756 | 329 | 3,085 | 6/6 |
| Compact fields | 6 | 2,706 | 357 | 3,063 | 6/6 |

The two later arms alternate order. The original calls occurred earlier. This small, selected comparison does not estimate a general success rate.

## Separate out-of-scope documentation edits

We replayed only the executable portion of edits that also tried to change the docstring. Each original proposal remains in the live ledger. Identical proposals from the same job can appear twice. A hypothetical skipped retry is shown only if the original first proposal would have passed every check.

| Job | Attempt | Body passed all cases | Actual final pass | Possible skipped tokens |
|---:|---:|---|---|---:|
| 122 | 1 | yes | no | 434 |
| 122 | 2 | yes | no | 0 |
| 126 | 1 | yes | yes | 391 |
| 144 | 1 | yes | no | 577 |
| 144 | 2 | yes | no | 0 |

Leaving the original documentation in place can create a contradiction. For example, the old description says the time formatter rounds when the repaired function truncates. Keep that edit for explicit review.

## Repeated exact strings

A model can optionally request a replacement at every identical read of an attribute or at every identical string literal. It must supply the exact number of occurrences. Each task has two fresh calls per model, one in each format. The Jinja and packaging tasks are historical. We designed the other two functions to exercise cases where only one branch should change.

| Edit language | Calls | Input | Output | Total tokens | Passed |
|---|---:|---:|---:|---:|---:|
| Unique only | 8 | 1,988 | 506 | 2,494 | 7/8 |
| Count allowed | 8 | 2,180 | 178 | 2,358 | 7/8 |

| Function | Model | Requested language | Parsed operation or error | Passed | Tokens |
|---|---|---|---|---|---:|
| name | gpt-6-luna | Unique only | unique | yes | 316 |
| name | gpt-6-luna | Count allowed | counted | yes | 278 |
| name | gpt-6.1-terra | Count allowed | count or boundary | no | 275 |
| name | gpt-6.1-terra | Unique only | unique | yes | 354 |
| format | gpt-6.1-terra | Unique only | unique | yes | 180 |
| format | gpt-6.1-terra | Count allowed | unique | yes | 204 |
| format | gpt-6-luna | Count allowed | unique | yes | 207 |
| format | gpt-6-luna | Unique only | unique | yes | 193 |
| tag | gpt-6-luna | Unique only | ambiguous | no | 521 |
| tag | gpt-6-luna | Count allowed | counted | yes | 477 |
| tag | gpt-6.1-terra | Count allowed | counted | yes | 474 |
| tag | gpt-6.1-terra | Unique only | unique | yes | 521 |
| status | gpt-6.1-terra | Unique only | unique | yes | 210 |
| status | gpt-6.1-terra | Count allowed | unique | yes | 220 |
| status | gpt-6-luna | Count allowed | unique | yes | 223 |
| status | gpt-6-luna | Unique only | unique | yes | 199 |

[Diagnostic design](FOLLOWUP.md) · [Count design](COUNTED.md) · [Analysis](secondary.json) · [Diagnostic calls](diagnostics.jsonl) · [Grades and split proposals](diagnostic-grades.jsonl) · [Edit calls](counted.jsonl) · [Edit grades](counted-grades.jsonl)
