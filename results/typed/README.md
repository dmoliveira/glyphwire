# Should a model say LF or List Failed?

**Keep short English labels when the model must choose.** Initials saved 1.2% of total tokens on Qwen and 1.5% on SmolLM2. They lost 38 and 42 previously correct suggestions respectively. Retrying in words increased token use by 88.2% and 94.5% compared with using words from the start. No model comparison qualified. For recognized requests, the host could return more verified answers directly without a model call.

[Interactive report](index.html) · [Qwen observations](coder.jsonl) · [SmolLM2 observations](smol.jsonl) · [Count follow-up](composition.json)

Download the HTML file and open it locally. It contains the paired observations and uses no external service. Select a model and inspect requests where the code lost a correct answer, a retry repaired a suggestion or the host withheld an unsupported reply.

![Offline report showing a rejected count instead of a list and the extra call needed to recover](preview.png)

In this example SmolLM2 saved one token by returning `CF` instead of `List Failed`. The code asks for a count where the user requested IDs. The host withheld the wrong type. A retry delivered the list but took 153 tokens in total, compared with 77 for words alone.

## What the two letters mean

For example, “How many jobs failed?” maps to `Count Failed` or `CF`. “List failed jobs” maps to `List Failed` or `LF`. The first letter selects the result type. The second selects the outcome. A single `H` means hold. Each model gets the same description of the possible operations, with a final instruction asking for words or initials. Constrained decoding limits replies to 11 exact strings.

The host independently checks the original question, run, attempt and job inventory. Unknown questions cannot authorize a result. The host also rejects a valid code for a different request, including one that would return the wrong type. An empty list and a count of zero are both successful answers. A hold never counts as a delivery.

## Live comparison

Each row covers 120 requests in two orders. The cases use 90 distinct English phrasings on 120 public workflow attempts. The expected suggestions include 90 lists, 90 counts and 60 holds after repetition. Of 180 requests for data, 166 had a usable page. The verifier could authorize 112 of those 166. The two models ran locally through llama.cpp b13368-7b923e60a with pinned Q4_K_M weights. The test used generated requests and archived workflow records. No live job was changed or submitted. Every delivered result matched an independent reading of the job records.

| Model | Method | Correct / 240 | List / 90 | Count / 90 | Hold / 60 | Delivered / 166 | Model calls | Input + output | Tokens | Seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen | words | 82 | 16 | 66 | 0 | 36 | 240 | 15,950 + 918 | 16,868 | 146.56 |
| Qwen | initials | 52 | 4 | 48 | 0 | 24 | 240 | 15,950 + 720 | 16,670 | 157.78 |
| Qwen | retry | 88 | 18 | 70 | 0 | 42 | 454 | 30,216 + 1,534 | 31,750 | 284.12 |
| SmolLM2 | words | 64 | 18 | 46 | 0 | 36 | 240 | 17,172 + 988 | 18,160 | 140.43 |
| SmolLM2 | initials | 22 | 4 | 18 | 0 | 8 | 240 | 17,172 + 720 | 17,892 | 118.53 |
| SmolLM2 | retry | 64 | 18 | 46 | 0 | 36 | 470 | 33,650 + 1,668 | 35,318 | 255.83 |

### What could a shorter reply save?

The ceiling below is the entire output share of the words baseline. Even a hypothetical zero-token reply could only remove that share if prompts were unchanged. Retry figures compare the two calls within the retry method. A repaired proposal was wrong before retry and correct afterward. A spoiled proposal changed in the opposite direction.

| Model | Input share | Output ceiling | Output tokens saved by initials | Retries | Extra tokens on second calls | Repaired | Spoiled |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen | 94.6% | 5.4% | 198 | 214 | 15,080 | 38 | 2 |
| SmolLM2 | 94.6% | 5.4% | 268 | 230 | 17,426 | 42 | 0 |

The retry is a fresh call with the same request and full words. It cannot supply missing evidence about intent. If the host already has enough information to detect a mismatch and provide an answer, the direct control below avoids a second call.

### Where suggestions went wrong

All 1,884 scored model calls returned valid syntax. Neither model produced a final hold for any of the 60 cases requiring one per method. In the initials method, SmolLM2 used only two of the 11 legal codes. It returned `CF` 212 times and `LF` 28 times, always choosing the failed outcome. Qwen used six codes, most often `CT` (114 times). Both models repeated all their final choices on the second sweep. Repetition provides timing pairs but no new independent evidence about accuracy.

Wrong non-hold choices include attempts to answer an out-of-contract request. Missed reads are holds on valid requests. The type and outcome columns apply to proposed reads on valid requests and can overlap. Correct but unrecognized suggestions could not be verified from the original wording.

| Model | Method | Wrong non-hold | Missed reads | Wrong type | Wrong outcome | Correct but unrecognized |
|---|---|---:|---:|---:|---:|---:|
| Qwen | words | 158 | 0 | 60 | 80 | 42 |
| Qwen | initials | 188 | 0 | 84 | 66 | 26 |
| Qwen | retry | 152 | 0 | 58 | 76 | 42 |
| SmolLM2 | words | 176 | 0 | 68 | 88 | 24 |
| SmolLM2 | initials | 218 | 0 | 74 | 144 | 12 |
| SmolLM2 | retry | 176 | 0 | 68 | 88 | 24 |

### Paired changes and timing uncertainty

Positive percentages mean the second method saved tokens or time. “Same” means both suggestions were correct. A lost success is a previously correct suggestion. New errors count newly wrong non-hold proposals at either step. Extra turns count paired attempts that took more model calls at equal or better correctness. The 95% time intervals resample 4,000 times by request, then by exact wording to account for repeated questions.

| Model | Change | Pairs | Token saving | Time saving | 95% by request | 95% by wording | Lost / gained | New errors | Extra turns |
|---|---|---|---:|---:|---|---|---:|---:|---:|
| Qwen | words → initials | all (240) | 1.2% | -7.7% | -22.6 to 5.2% | -21.6 to 5.2% | 38 / 8 | 38 | 0 |
| Qwen | words → initials | same (44) | 1.4% | -12.8% | -33.4 to 7.4% | -40.7 to 9.4% | — | — | — |
| Qwen | words → retry | all (240) | -88.2% | -93.9% | -116.6 to -73.2% | -114.8 to -74.5% | 0 / 6 | 38 | 214 |
| Qwen | words → retry | same (82) | -74.9% | -97.9% | -139.9 to -64.7% | -146.0 to -60.1% | — | — | — |
| Qwen | initials → retry | all (240) | -90.5% | -80.1% | -97.4 to -64.2% | -96.2 to -65.0% | 2 / 38 | 2 | 212 |
| Qwen | initials → retry | same (50) | -49.5% | -33.1% | -63.6 to -8.6% | -65.3 to -7.4% | — | — | — |
| SmolLM2 | words → initials | all (240) | 1.5% | 15.6% | 9.4 to 21.1% | 9.8 to 21.2% | 42 / 0 | 42 | 0 |
| SmolLM2 | words → initials | same (22) | 1.3% | 18.9% | 5.1 to 32.6% | 4.7 to 32.7% | — | — | — |
| SmolLM2 | words → retry | all (240) | -94.5% | -82.2% | -93.8 to -71.8% | -94.0 to -71.1% | 0 / 0 | 42 | 230 |
| SmolLM2 | words → retry | same (64) | -83.1% | -68.3% | -89.0 to -49.4% | -91.2 to -46.0% | — | — | — |
| SmolLM2 | initials → retry | all (240) | -97.4% | -115.8% | -127.3 to -104.6% | -126.6 to -105.6% | 0 / 42 | 0 | 230 |
| SmolLM2 | initials → retry | same (22) | -56.1% | -88.4% | -147.7 to -41.9% | -170.2 to -32.7% | — | — | — |

The machine was busy and its load changed substantially. Both orders are retained. Latency intervals reflect this run only. A measured difference on a local model cannot establish an improvement in an entire coding session.

| Model | Method | First pass s | Reverse pass s | Median ms | p95 ms | p99 ms |
|---|---|---:|---:|---:|---:|---:|
| Qwen | words | 23.61 | 122.95 | 293.0 | 1955.7 | 3625.6 |
| Qwen | initials | 23.67 | 134.12 | 308.5 | 2373.6 | 3144.6 |
| Qwen | retry | 42.72 | 241.39 | 544.3 | 3719.2 | 6096.3 |
| SmolLM2 | words | 76.26 | 64.17 | 537.0 | 1091.3 | 1293.3 |
| SmolLM2 | initials | 64.81 | 53.73 | 481.8 | 877.2 | 1068.6 |
| SmolLM2 | retry | 137.25 | 118.58 | 1026.7 | 1849.0 | 2183.1 |

## Could a local grammar do better?

The original host, used directly, returned **56 of 83 answerable requests** without inference. It delivered 38 lists and 18 counts, including 22 empty lists and 13 zero counts. It held the 30 unsupported requests and seven valid requests on unavailable pages. We checked all 11 possible proposals on each of the 120 cases and blocked all 280 changed-page tests.

We then extended only the local count grammar by combining the previous outcome predicates with explicit count forms. All original results were preserved. The revised host returned **73 of 83 (88.0%)**, adding 17 correct counts on this development set. This is a separate experiment. We did not change the live model verifier.

| New count phrasing | Previous | Extended |
|---|---:|---:|
| Adjective before the noun | 0/40 | 35/40 |
| Relative clause | 0/40 | 35/40 |
| Indirect question | 0/40 | 0/40 |
| Total | 0/120 | 70/120 |

This is 24 authored patterns across five outcomes. The extension missed the 90% coverage target. It rejected all 980 negative examples and preserved the earlier 225 list interpretations. Three seeded page assignments yielded 335 answerable requests, 196 correct counts including 146 zeros, 139 unresolved requests and 25 unavailable pages. No wrong count was released. All 588 changed deliveries were rejected on these fresh assignments, plus 219 on development. Repeated templates limit the conclusions about real traffic.

## Reproduce

The [frozen model comparison](https://github.com/dmoliveira/glyphwire/commit/3450de8), [local follow-up](https://github.com/dmoliveira/glyphwire/commit/7b8fc83) and [new count questions](https://github.com/dmoliveira/glyphwire/commit/a83f044) are separate commits. Run these commands with Python 3.12 from the repository root.

```sh
python -m unittest tests.test_typed_dispatch
python -m bench.typed.count_report
python -m bench.typed.report coder
python -m bench.typed.report smol
python -m bench.typed.explorer
python scripts/evaluate_efficiency.py --strict-tasks --compact --by-order --input runs/typed/coder-words-initials-pairs.json
```

The last command can exit nonzero for a regression. The replay checks hashes, order, raw replies, scores and verified deliveries. Timing and token counts are archived measurements. For new inference, follow the [pinned local server setup](../../docs/accuracy/reproduce.md#repeat-local-inference) with port 18736, seed 72, temperature zero and a 96-token output cap. Run `python -m bench.typed.study coder --run` followed by `python -m bench.typed.report coder --fresh`. Repeat with the smol checkpoint. New observations go to exclusive files in the ignored runs directory.

## Design frozen before generation

Ask two local models to propose a typed read for an already scoped GitHub Actions attempt. The first field selects List (return all matching IDs) or Count. The second selects Failed, Passed, Skipped, Canceled or Timeout. Hold is a separate response. No writes or shell commands. The user wording is unchanged. The proposal is never trusted to choose a source or expand the original request.

The 120 cases assign generated questions to distinct archived public workflow attempts in three seeded groups. Per group there are 15 lists, 15 counts and 10 out-of-contract requests. Templates repeat. These are development workloads. The cases exercise the limited existing list compiler and the released count grammar. Counts are distinct from lists even when both refer to no matching jobs.

Compare **words** (List Failed), **initials** (LF) and **retry**. Both representations use the same description and order of choices. Only the last instruction and constrained output vocabulary change. In retry, start with initials. If the output is malformed or differs from the host's verified request type, make one fresh words call and use its response. For unrecognized text the host expects Hold. A retry never grants permission. If the page alone is unavailable, do not retry for that reason. A proposal can release a list or count only if the complete original wording is recognized, the typed proposal agrees and the scoped inventory and result verify. Hold on all other inputs.

Primary comparison is words to initials. Compare words to retry and initials to retry separately. Score exact suggestions, wrong initial or final proposals, correct holds, actual verified deliveries, lost successes, new wrong proposals, extra turns at equal or better accuracy, total tokens and elapsed time. Include validation, checking and retries. Exclude model startup, warmup, fixture loading, scoring and disk writes. Randomize order and reverse it on a second sweep. Use pinned Q4_K_M Qwen2.5 Coder 1.5B and SmolLM2 1.7B with one slot, seed 72, temperature zero and no prompt caching. Use paired bootstrap intervals clustered by request. Report a sensitivity check grouped by wording.

Require zero wrong deliveries, no lost successes or new wrong proposals and no extra turns at equal or better accuracy. Target at least 90% coverage on answerable inputs, at least 20% fewer total tokens, a lower 95% time saving above 10% on all pairs and joint successes, and at most 5% p95 regression. Compare with the separate model-free control. Treat any unrecognized answerable request as unresolved even if the suggestion is correct.

## Separate follow-up after seeing the direct coverage ceiling

The frozen host recognized 60 of the 90 valid requests, with complete evidence on 56. It was particularly weak on counts. Test a local extension that uses the same predicates and adjectives under explicit count phrases. Never interpret a vague request for a total or an extra condition by itself. The model study above continues to use the unchanged original verifier.

Treat the original 120 inputs as development examples. Freeze the extension before writing a new count-only wording challenge. Test for wrong type, wrong predicate, dropped earlier answers, and changed page acceptance. Include unfamiliar wording, time or branch conditions, negation, combined requests, lists and non-count questions. Report distinct phrasings separately from repeated page checks. Keep the same 90% target. Do not retune on the new results.
