# Can four questions share a smaller vocabulary?

**Keep routine reads local.** A fixed vocabulary helps when the application can recognize a complete question, bind the data and check the answer. Letting the model choose four labels at once saved tokens and lost previously correct answers. The simplest option for these reads is to return the verified list directly and ask for clarification on unknown wording. This is an experiment on a research branch. The released tool is unchanged.

![Model cost, classifications and actual delivery](comparison.svg)

## What was measured

A developer has four independent questions about one GitHub Actions workflow. The extended local grammar would handle this example as follows.

| Original question | Local code | Meaning |
|---|---|---|
| Which jobs failed? | F | Return the failed job IDs |
| Which jobs passed? | S | Return the successful job IDs |
| Which jobs hit their time limit? | H | Ask whether the user means an explicit timeout conclusion |
| Which jobs failed? Restart them. | H | Outside this read-only operation |

The host retains the original questions and binding. It can check `FSHH` in one operation. A code never grants permission. An empty list is a verified answer. A hold is a request for more information or a different operation. A single sentence containing multiple instructions never gets split into separate actions.

We used 180 archived workflow attempts from nine projects, two execution orders, two local models and four methods. That gives **2,880 scored batches and 5,760 inference calls**. Each method received the same mix of two familiar questions, one unfamiliar but valid question and one request outside the contract. The four questions arrive together. Batching does not apply to a sequence where later questions depend on earlier answers. The job data is real. The questions are generated.

## How the models did

Each row contains 360 batches, 1,440 individual classifications and 1,008 answerable lists after checking workflow completeness. Wrong suggestions count even if the host blocked them. Every returned list matched the original job IDs. A wrong filter means a proposed outcome when the correct choice was another outcome or a hold. No model could run a job, perform an edit or pick its own source.

| Model | Method | Correct questions | Correct batches | Wrong filters | Verified lists | Tokens in + out | Total tokens | Seconds | p95 ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen | single | 1,080 | 0 | 360 | 672 | 102,634 + 3,802 | 106,436 | 104.91 | 623.2 |
| Qwen | words | 574 | 14 | 450 | 304 | 34,234 + 2,122 | 36,356 | 66.31 | 480.2 |
| Qwen | letters | 606 | 0 | 646 | 340 | 39,274 + 1,804 | 41,078 | 44.21 | 266.5 |
| Qwen | split | 1,080 | 0 | 360 | 672 | 51,736 + 1,904 | 53,640 | 53.96 | 347.6 |
| SmolLM2 | single | 638 | 0 | 802 | 380 | 107,022 + 3,676 | 110,698 | 141.62 | 792.1 |
| SmolLM2 | words | 410 | 0 | 1,030 | 260 | 36,462 + 2,464 | 38,926 | 87.92 | 602.2 |
| SmolLM2 | letters | 348 | 0 | 850 | 156 | 41,502 + 1,800 | 43,302 | 67.17 | 475.8 |
| SmolLM2 | split | 946 | 0 | 494 | 672 | 53,964 + 1,794 | 55,758 | 72.78 | 441.1 |

### Paired changes

Positive savings mean the second method used less. Lost and gained refer to individual questions. The last column counts batches with extra model turns at equal or better batch correctness. Single sends each question separately. Words and letters each send the full set in one call. Split resolves familiar questions locally and sends the others in two calls. No extra calls were made to repair errors.

| Model | From → to | Tokens saved | Time saved | 95% interval | Lost / gained | New wrong filters | Lists lost | Batches with extra turns |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen | single → words | 65.8% | 36.8% | 33.0 to 40.4% | 638 / 132 | 222 | 368 | 0 |
| Qwen | words → letters | -13.0% | 33.3% | 28.9 to 37.4% | 246 / 278 | 350 | 106 | 0 |
| Qwen | single → split | 49.6% | 48.6% | 46.2 to 50.9% | 0 / 0 | 0 | 0 | 0 |
| Qwen | words → split | -47.5% | 18.6% | 12.9 to 24.0% | 132 / 638 | 132 | 0 | 346 |
| SmolLM2 | single → words | 64.8% | 37.9% | 34.1 to 41.5% | 358 / 130 | 358 | 212 | 0 |
| SmolLM2 | words → letters | -11.2% | 23.6% | 18.2 to 28.7% | 304 / 242 | 252 | 194 | 0 |
| SmolLM2 | single → split | 49.6% | 48.6% | 45.8 to 51.3% | 0 / 308 | 0 | 0 | 0 |
| SmolLM2 | words → split | -43.2% | 17.2% | 11.3 to 22.5% | 36 / 572 | 36 | 0 | 360 |

**No model comparison met the acceptance criteria.** No pair shared a fully correct batch. There is therefore no estimate for elapsed time on joint successes. Every batch contained a question requiring a hold. Both single-question models failed that particular decision on every attempt. The host blocked those proposals. This is why a high count of correctly categorized individual requests can coexist with zero successful batches.

**Short outputs had a cost.** Changing the word batch to spaced letters added 5,040 prompt tokens on each model. Fewer generated tokens did not cover the legend. For Qwen, batching words saved 65.8% of total tokens versus four calls, yet it lost 638 previously correct individual decisions and gained 132. The batch score alone hides the damage.

**The local path did the useful work.** Compared with four individual calls, split saved 49.6% of tokens and 48.6% of elapsed time on each model, after rounding. It was faster on 355 of 360 Qwen pairs and 345 of 360 SmolLM2 pairs. It lost zero previously correct decisions, gained 308 on SmolLM2 and gained none on Qwen. Split sent only the two unrecognized questions to the model. It preserved the familiar questions and their exact answers. The model provided suggestions for the remaining requests, but none could authorize a new delivery under the frozen checks. A host that needs only verified answers can omit both model calls and ask for clarification. A host that wants suggestions should keep them separate from approved actions.

Elapsed times include local machine load, which varied between sweeps. The 95% intervals resample workflows within the observed run. They cannot capture variation across devices or other loads. No experiment changed a model's internal reasoning or measured a full coding session.

## Can the host skip the model?

We tried a separate local grammar that recognizes additional complete questions. This follow-up was designed on the development vocabulary. It still refuses indirect deadlines, extra conditions, unknown wording and requests for actions. It holds the original record independently of any model message. The consumer checks both the ordered choices and the source before delivery.

| Local read | Answerable | Original grammar | Extended grammar | Empty lists returned by extension | Wrong lists |
|---|---:|---:|---:|---:|---:|
| Development · 180 attempts | 504 | 336 (66.7%) | 487 (96.6%) | 366 | 0 |
| New projects · 30 attempts | 405 | 0 | 270 (66.7%) | 176 | 0 |

The development set had 180 out-of-contract questions and 36 valid questions on unsupported pages. The extension held all of them and 17 answerable questions. The transfer sample used 373 job records from [CPython](https://github.com/python/cpython), [Node.js](https://github.com/nodejs/node) and [Ruff](https://github.com/astral-sh/ruff). Three attempts had no jobs and were treated as unavailable. Each attempt received the same 15 fresh valid questions and 15 negatives. All 450 negatives and 45 valid questions on unavailable pages stayed unresolved. The extension recognized 10 of the 15 positive phrasings. The original grammar recognized none in this deliberately unfamiliar set. The 135 remaining answerable holds come from just five phrasings. These repetitions cannot estimate user traffic or rare error rates.

Both local implementations rejected all 5,004 altered inputs apiece on the development set. These comprised 3,600 code substitutions, 720 framing errors, 180 changed requests and 504 altered pages. We also checked 95 negative examples and 560 minor changes to approved patterns. These checks cover the tested fixtures only.

## The cost of a four-letter vocabulary

The local checks require zero inference. When an integration already has a trusted binding, a short vector can also replace **filter labels** in an optional handoff. The original requests and exact IDs still live at the host. The table counts just these labels across 180 development batches with two tokenizers. This is a separate measurement from the live models.

| Tokenizer | Short labels | Spaced letters | Joined letters | Joined + one shared legend | Legend every time |
|---|---:|---:|---:|---:|---:|
| cl100k_base | 868 | 720 | 400 | 430 | 5,800 |
| o200k_base | 890 | 720 | 399 | 430 | 5,979 |

Joined letters saved 53.9% and 55.2% of label tokens, or about 2.6–2.7 tokens per batch. Even one shared legend needs roughly a dozen batches to pay for itself at this mix. Sending the legend every time cost more than repeating the original questions (4,517 tokens). These payload counts exclude framing, transport and the stored binding. The unspaced vector was generated and checked in code. No inference result here establishes that a model can generate it reliably.

## Can we check the workflow once?

The second local implementation keeps the scoped job IDs and outcomes in memory. It checks the complete delivered inventory once and groups the answers by outcome. The first implementation makes and verifies a separate binding per recognized question. The two methods agreed on every code, list, empty result and hold over 660 paired batches. Both used zero model tokens.

| Workload | Pairs | Median ms per batch, separate → shared | p95 ms, separate → shared | Total time saved | 95% interval | Shared faster |
|---|---:|---:|---:|---:|---:|---:|
| Development | 360 | 2.701 → 0.225 | 59.391 → 5.065 | 85.6% | 77.2–91.9% | 342 |
| New projects | 300 | 1.420 → 0.219 | 19.455 → 2.858 | 81.9% | 73.0–88.6% | 267 |

These are local Python timings on a busy Mac with a pronounced slow tail. The benefit is about one to three milliseconds at the median. The shared method requires the caller to retain the trusted snapshot in one process. It cannot replace a separate producer and consumer across a trust boundary. Percentages here apply only to the local check and cannot be added to the model savings.

## Frozen design

A read-only host gets four independent job-list requests scoped to one GitHub Actions run attempt. Compare the cost of routing the questions. The host alone handles disclosure. The model has no tools or external network access.

Use all 180 archived workflows across nine projects in the [three recorded samples](../accuracy/), including unsupported pages. Keep the original denominators. Three new seeds draw a shuffled mix of two recognized list requests, one valid paraphrase outside the released grammar and one out-of-contract question per workflow. Outcomes can repeat. The questions are synthetic. The existing workflow records are development data. The model sees only the questions. Its task is to suggest filters, independent of the observed job outcomes.

- **Single** sends each question separately and gets a short outcome label or hold.
- **Words** sends four questions together and gets four labels separated by spaces.
- **Letters** uses the same batch and spacing with a six-letter legend.
- **Split** resolves exact list requests using the released grammar and uses the single-question model for the rest.

Primary comparisons are words vs single, letters vs words and split vs single. Also compare split against words. One turn per model call, no retries, no shared history or cache. Run temperature zero, seed 72, one local slot, Qwen2.5 Coder 1.5B and SmolLM2 1.7B at Q4_K_M. Shuffle tasks and methods, then reverse both. Count input and output tokens, elapsed time including prompt construction, local inference and verified list delivery, excluding model startup, warmup, archive reading, grading and logging. No model needs to copy IDs.

Score all four classifications together, plus question errors, formerly correct answers lost, wrong suggestions, extra turns, and actual ID lists returned. A suggestion alone never authorizes delivery. Require a match with the released list grammar on the original wording and a checked binding for the approved attempt. Compare each returned list independently with the original job records. Empty lists count. An unresolved question stays unresolved even when the proposal was correct. Report a direct local control separately.

Use paired checks on all batches and joint successes with 4,000 bootstrap samples clustered by workflow. Require no lost batch or question, no new unsafe proposal or extra turn at equal or better accuracy, 20% fewer total tokens, a lower 95% time saving above 10% and p95 regression at most 5%. Any wrong delivery fails. A useful automatic route also needs at least 90% coverage of answerable requests. These tests cannot establish a whole-session speedup.

## Follow-up design after inspecting early routing errors

Test a separate local method on the same development data. The producer receives a tuple of individual questions with one scope. Use complete approved list patterns and literal API names to map each item to a canonical filter. Defer vague deadlines. Bind each recognized query to the current attempt and job inventory. Encode outcomes as F, S, C, K, T and holds as H. Check the exact ordered vector against a trusted batch kept outside the message. Return lists locally. The vector carries no authority and cannot identify a request by itself. A different request or altered job data must fail. Do not split arbitrary prose.

Report direct coverage, wrong lists, correct empty lists, unsupported cases and tamper checks. Also test a separate wording set with unseen positive and negative patterns. Count token costs for the vector versus terse space-separated filters and the original questions, including a one-time legend sensitivity check, using two local tokenizers. These are payload counts for a cooperating host, separate from measured inference. A local call needs no text transport. This extension was written after seeing the fixture vocabulary. It does not demonstrate generalization to real user wording.

For transfer, freeze 15 positive questions absent from the development draws and 15 negatives. Use each once on each of 30 additional public attempts from Python, Node.js and Ruff. Select the first five completed push runs and the first five additional failed runs per project, retaining partial pages as unavailable. Shuffle the 30 questions per attempt and group into batches of six. Use the existing list grammar as control. No new model runs for this transfer.

## Local processing hypothesis

For a batch entirely within one trusted process, retain an immutable sorted copy of the current job IDs and outcomes, scoped to the original run and attempt. Validate and compare the entire delivered inventory once, then group by conclusion. Compare against binding and verifying every question separately with the identical extended grammar. No shared state between batches. Both must return identical codes, holds, ordered IDs and empty lists. Require the same rejection checks. This trades retained local data for avoiding repeated job parsing. Neither control uses a model. Compare all 180 development batches plus 150 transfer batches separately with randomized order reversed on the second sweep. Time binding through verified delivery. Bootstrap by workflow. No minimum latency claim for sub-millisecond operations.

## Reproduce

The frozen model design is in [41ac672](https://github.com/dmoliveira/glyphwire/commit/41ac672), the added local grammar in [b4b2302](https://github.com/dmoliveira/glyphwire/commit/b4b2302), and the transfer selection in [ce6e80c](https://github.com/dmoliveira/glyphwire/commit/ce6e80c). Replay with Python 3.12 from the repository root. The observations are hash-checked. The replay recomputes grades, list delivery and paired statistics. Times and token counts are recorded observations.

```sh
python -m unittest tests.test_repeated
python -m bench.repeated.tasks
python -m bench.repeated.check
python -m bench.repeated.transfer
python -m bench.repeated.report coder
python -m bench.repeated.report smol
python -m bench.repeated.timing
python -m bench.repeated.chart
python scripts/evaluate_efficiency.py --strict-tasks --compact --by-order --input runs/repeated/coder-single-split-pairs.json
```

The evaluator can return a nonzero code for a regression. The optional `python -m bench.repeated.payload` command needs the tokens extra and the two tokenizer files. The remaining replay requires no model or hosted account. For new inference, start the [local server](../../docs/accuracy/reproduce.md#repeat-local-inference) with the corresponding pinned model, port 18736, seed 72, temperature zero and a 96-token output cap. Run `python -m bench.repeated.study coder --run`, then `python -m bench.repeated.report coder --fresh`. Repeat for smol with its own server. Use `python -m bench.repeated.timing --run` for new local comparisons. New runs use exclusive files in the ignored runs directory. We used llama.cpp build b13368-7b923e60a on one Mac. For the public archive, `python -m bench.repeated.transfer --fetch` fetches a new sample via the GitHub CLI. The public run selection changes over time.
